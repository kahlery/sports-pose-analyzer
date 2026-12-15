// Package worker is a small HTTP client for the Python analysis worker.
package worker

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
)

// Client talks to the worker's /analyze endpoint.
type Client struct {
	BaseURL string
	HTTP    *http.Client
}

// New returns a worker client for the given base URL.
func New(baseURL string, httpClient *http.Client) *Client {
	if httpClient == nil {
		httpClient = http.DefaultClient
	}
	return &Client{BaseURL: baseURL, HTTP: httpClient}
}

// Result mirrors the worker's /analyze JSON response.
type Result struct {
	FPS           float64         `json:"fps"`
	Frames        int             `json:"frames"`
	AnnotatedName string          `json:"annotated_name"`
	Summary       json.RawMessage `json:"summary"`
}

type analyzeRequest struct {
	InputPath string `json:"input_path"`
	OutputDir string `json:"output_dir"`
}

// Analyze runs the pipeline on inputPath, writing outputs to outputDir. The
// provided context bounds the (potentially long) call.
func (c *Client) Analyze(ctx context.Context, inputPath, outputDir string) (*Result, error) {
	body, err := json.Marshal(analyzeRequest{InputPath: inputPath, OutputDir: outputDir})
	if err != nil {
		return nil, err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost,
		c.BaseURL+"/analyze", bytes.NewReader(body))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")

	resp, err := c.HTTP.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	data, _ := io.ReadAll(resp.Body)
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("worker returned %d: %s", resp.StatusCode, string(data))
	}

	var result Result
	if err := json.Unmarshal(data, &result); err != nil {
		return nil, fmt.Errorf("decode worker response: %w", err)
	}
	return &result, nil
}
