// Package config loads the backend configuration from the environment.
package config

import (
	"fmt"
	"os"
	"strconv"
)

// Config holds every runtime setting the backend needs.
type Config struct {
	DatabaseURL    string
	JWTSecret      string
	WorkerURL      string
	MediaDir       string
	FrontendOrigin string
	Port           string
	// AuthDisabled turns on demo mode: no token is required and every request
	// is resolved to a single shared demo user. Off (JWT required) by default.
	AuthDisabled bool
	// SampleDir, when non-empty, enables POST /api/videos/sample, which seeds a
	// clip from this directory into the normal analysis pipeline. Empty = off.
	SampleDir string
}

// Load reads configuration from environment variables, applying sensible
// defaults for local development. DATABASE_URL is always required; JWT_SECRET
// is required unless CARVE_AUTH_DISABLED is true.
func Load() (*Config, error) {
	c := &Config{
		DatabaseURL:    os.Getenv("DATABASE_URL"),
		JWTSecret:      os.Getenv("JWT_SECRET"),
		WorkerURL:      envOr("WORKER_URL", "http://localhost:9000"),
		MediaDir:       envOr("MEDIA_DIR", "./media"),
		FrontendOrigin: envOr("FRONTEND_ORIGIN", "http://localhost:5173"),
		Port:           envOr("PORT", "8080"),
		AuthDisabled:   envBool("CARVE_AUTH_DISABLED", false),
		SampleDir:      os.Getenv("CARVE_SAMPLE_DIR"),
	}
	if c.DatabaseURL == "" {
		return nil, fmt.Errorf("DATABASE_URL is required")
	}
	if c.JWTSecret == "" && !c.AuthDisabled {
		return nil, fmt.Errorf("JWT_SECRET is required")
	}
	return c, nil
}

func envOr(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

// envBool parses a boolean env var (1/t/true/…); unset or unparseable falls
// back to the default.
func envBool(key string, fallback bool) bool {
	v := os.Getenv(key)
	if v == "" {
		return fallback
	}
	b, err := strconv.ParseBool(v)
	if err != nil {
		return fallback
	}
	return b
}
