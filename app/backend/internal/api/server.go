// Package api wires the HTTP router and request handlers together.
package api

import (
	"context"
	"encoding/json"
	"net/http"
	"time"

	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
	"github.com/go-chi/cors"

	"carve/backend/internal/auth"
	"carve/backend/internal/config"
	"carve/backend/internal/store"
	"carve/backend/internal/worker"
)

// Server holds the dependencies shared across handlers.
type Server struct {
	cfg    *config.Config
	store  *store.Store
	worker *worker.Client
	// demoUser is the shared user resolved for every request when
	// cfg.AuthDisabled is true; zero-value otherwise.
	demoUser store.User
}

// NewServer builds the configured HTTP handler. When cfg.AuthDisabled is true,
// demoUser is the shared demo account every request is resolved to.
func NewServer(cfg *config.Config, st *store.Store, wk *worker.Client, demoUser store.User) http.Handler {
	s := &Server{cfg: cfg, store: st, worker: wk, demoUser: demoUser}

	r := chi.NewRouter()
	r.Use(middleware.RequestID)
	r.Use(middleware.RealIP)
	r.Use(middleware.Logger)
	r.Use(middleware.Recoverer)
	r.Use(cors.Handler(cors.Options{
		AllowedOrigins:   []string{cfg.FrontendOrigin},
		AllowedMethods:   []string{http.MethodGet, http.MethodPost, http.MethodOptions},
		AllowedHeaders:   []string{"Authorization", "Content-Type"},
		AllowCredentials: false,
		MaxAge:           300,
	}))

	r.Get("/health", s.handleHealth)

	r.Route("/api", func(r chi.Router) {
		r.Post("/auth/register", s.handleRegister)
		r.Post("/auth/login", s.handleLogin)

		r.Group(func(r chi.Router) {
			// In demo mode every request is resolved to the demo user with no
			// token check; otherwise a valid JWT is required (unchanged).
			if cfg.AuthDisabled {
				r.Use(auth.DemoMiddleware(demoUser.ID))
			} else {
				r.Use(auth.Middleware(cfg.JWTSecret))
			}
			r.Get("/me", s.handleMe)
			r.Post("/videos", s.handleUpload)
			r.Post("/videos/sample", s.handleSample)
			r.Get("/videos", s.handleListVideos)
			r.Get("/videos/{id}", s.handleGetVideo)
			r.Get("/videos/{id}/annotated", s.handleAnnotated)
		})
	})

	return r
}

func (s *Server) handleHealth(w http.ResponseWriter, _ *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

// ---- helpers ------------------------------------------------------------

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func writeError(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}

// backgroundTimeout bounds a single asynchronous worker analysis call.
const backgroundTimeout = 30 * time.Minute

func newBackgroundContext() (context.Context, context.CancelFunc) {
	return context.WithTimeout(context.Background(), backgroundTimeout)
}
