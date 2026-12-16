package api

import (
	"context"
	"errors"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"github.com/go-chi/chi/v5"
	"github.com/google/uuid"

	"carve/backend/internal/auth"
	"carve/backend/internal/store"
)

// allowedExts are the upload container formats Carve accepts.
var allowedExts = map[string]bool{".mp4": true, ".mov": true, ".webm": true}

const maxUploadBytes = 512 << 20 // 512 MiB

func (s *Server) handleUpload(w http.ResponseWriter, r *http.Request) {
	userID := auth.UserID(r.Context())

	r.Body = http.MaxBytesReader(w, r.Body, maxUploadBytes)
	if err := r.ParseMultipartForm(32 << 20); err != nil {
		writeError(w, http.StatusBadRequest, "could not parse upload")
		return
	}
	file, header, err := r.FormFile("file")
	if err != nil {
		writeError(w, http.StatusBadRequest, "missing file field")
		return
	}
	defer file.Close()

	ext := strings.ToLower(filepath.Ext(header.Filename))
	if !allowedExts[ext] {
		writeError(w, http.StatusBadRequest, "unsupported format (use mp4/mov/webm)")
		return
	}

	storedName := uuid.NewString() + ext
	if err := os.MkdirAll(s.cfg.MediaDir, 0o755); err != nil {
		writeError(w, http.StatusInternalServerError, "could not prepare storage")
		return
	}
	dstPath := filepath.Join(s.cfg.MediaDir, storedName)
	dst, err := os.Create(dstPath)
	if err != nil {
		writeError(w, http.StatusInternalServerError, "could not store file")
		return
	}
	if _, err := io.Copy(dst, file); err != nil {
		dst.Close()
		_ = os.Remove(dstPath)
		writeError(w, http.StatusInternalServerError, "could not write file")
		return
	}
	dst.Close()

	video, err := s.store.CreateVideo(r.Context(), userID, header.Filename, storedName)
	if err != nil {
		_ = os.Remove(dstPath)
		writeError(w, http.StatusInternalServerError, "could not create video record")
		return
	}

	go s.processVideo(video.ID, dstPath)

	writeJSON(w, http.StatusCreated, toDetail(video))
}

// handleSample seeds a clip from the configured CARVE_SAMPLE_DIR into the
// normal analysis pipeline for the current user. Downstream behaviour is
// identical to a real upload (status processing -> worker -> done). When the
// directory is unset or contains no usable clip it returns a clear 4xx rather
// than crashing.
func (s *Server) handleSample(w http.ResponseWriter, r *http.Request) {
	userID := auth.UserID(r.Context())

	if s.cfg.SampleDir == "" {
		writeError(w, http.StatusNotFound, "sample clips are not configured")
		return
	}

	srcPath, srcName, err := pickSample(s.cfg.SampleDir)
	if err != nil {
		writeError(w, http.StatusNotFound, "no sample clips available")
		return
	}

	ext := strings.ToLower(filepath.Ext(srcName))
	storedName := uuid.NewString() + ext
	if err := os.MkdirAll(s.cfg.MediaDir, 0o755); err != nil {
		writeError(w, http.StatusInternalServerError, "could not prepare storage")
		return
	}
	dstPath := filepath.Join(s.cfg.MediaDir, storedName)
	if err := copyFile(srcPath, dstPath); err != nil {
		_ = os.Remove(dstPath)
		writeError(w, http.StatusInternalServerError, "could not copy sample clip")
		return
	}

	video, err := s.store.CreateVideo(r.Context(), userID, srcName, storedName)
	if err != nil {
		_ = os.Remove(dstPath)
		writeError(w, http.StatusInternalServerError, "could not create video record")
		return
	}

	go s.processVideo(video.ID, dstPath)

	writeJSON(w, http.StatusCreated, toDetail(video))
}

// pickSample returns the path and base name of the first usable (alphabetical)
// sample clip in dir, or an error if none is found.
func pickSample(dir string) (path, name string, err error) {
	entries, err := os.ReadDir(dir)
	if err != nil {
		return "", "", err
	}
	names := make([]string, 0, len(entries))
	for _, e := range entries {
		if e.IsDir() {
			continue
		}
		if allowedExts[strings.ToLower(filepath.Ext(e.Name()))] {
			names = append(names, e.Name())
		}
	}
	if len(names) == 0 {
		return "", "", errors.New("no sample clips found")
	}
	sort.Strings(names)
	return filepath.Join(dir, names[0]), names[0], nil
}

// copyFile copies src to dst, creating dst (truncating any existing file).
func copyFile(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.Create(dst)
	if err != nil {
		return err
	}
	if _, err := io.Copy(out, in); err != nil {
		out.Close()
		return err
	}
	return out.Close()
}

// processVideo runs asynchronously after an upload: it marks the video
// processing, invokes the worker, and records the result (done / error).
func (s *Server) processVideo(videoID, inputPath string) {
	ctx, cancel := newBackgroundContext()
	defer cancel()

	if err := s.store.SetVideoStatus(ctx, videoID, "processing", ""); err != nil {
		log.Printf("video %s: failed to set processing: %v", videoID, err)
		return
	}

	outputDir := filepath.Join(s.cfg.MediaDir, videoID)
	if err := os.MkdirAll(outputDir, 0o755); err != nil {
		s.failVideo(ctx, videoID, "could not create output dir: "+err.Error())
		return
	}

	result, err := s.worker.Analyze(ctx, inputPath, outputDir)
	if err != nil {
		s.failVideo(ctx, videoID, err.Error())
		return
	}

	if err := s.store.CreateAnalysis(ctx, videoID, result.Summary,
		result.AnnotatedName, result.FPS, result.Frames); err != nil {
		s.failVideo(ctx, videoID, "could not save analysis: "+err.Error())
		return
	}
	if err := s.store.SetVideoStatus(ctx, videoID, "done", ""); err != nil {
		log.Printf("video %s: failed to set done: %v", videoID, err)
	}
}

func (s *Server) failVideo(ctx context.Context, videoID, msg string) {
	log.Printf("video %s: analysis failed: %s", videoID, msg)
	if err := s.store.SetVideoStatus(ctx, videoID, "error", msg); err != nil {
		log.Printf("video %s: failed to set error status: %v", videoID, err)
	}
}

func (s *Server) handleListVideos(w http.ResponseWriter, r *http.Request) {
	userID := auth.UserID(r.Context())
	videos, err := s.store.ListVideos(r.Context(), userID)
	if err != nil {
		writeError(w, http.StatusInternalServerError, "could not list videos")
		return
	}
	items := make([]videoListItem, 0, len(videos))
	for _, v := range videos {
		items = append(items, toListItem(v))
	}
	writeJSON(w, http.StatusOK, items)
}

func (s *Server) handleGetVideo(w http.ResponseWriter, r *http.Request) {
	userID := auth.UserID(r.Context())
	id := chi.URLParam(r, "id")

	video, err := s.store.GetVideo(r.Context(), id, userID)
	if err != nil {
		if errors.Is(err, store.ErrNotFound) {
			writeError(w, http.StatusNotFound, "not found")
			return
		}
		writeError(w, http.StatusInternalServerError, "could not load video")
		return
	}
	writeJSON(w, http.StatusOK, toDetail(video))
}

func (s *Server) handleAnnotated(w http.ResponseWriter, r *http.Request) {
	userID := auth.UserID(r.Context())
	id := chi.URLParam(r, "id")

	video, err := s.store.GetVideo(r.Context(), id, userID)
	if err != nil || video.Analysis == nil || video.Analysis.AnnotatedName == nil {
		writeError(w, http.StatusNotFound, "not found")
		return
	}

	path := filepath.Join(s.cfg.MediaDir, id, *video.Analysis.AnnotatedName)
	f, err := os.Open(path)
	if err != nil {
		writeError(w, http.StatusNotFound, "annotated video not available")
		return
	}
	defer f.Close()
	stat, err := f.Stat()
	if err != nil {
		writeError(w, http.StatusNotFound, "annotated video not available")
		return
	}

	w.Header().Set("Content-Type", "video/mp4")
	// ServeContent handles Range requests so <video> seeking works.
	http.ServeContent(w, r, *video.Analysis.AnnotatedName, stat.ModTime(), f)
}
