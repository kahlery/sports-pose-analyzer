// Command backend is the Carve HTTP API server.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"carve/backend/internal/api"
	"carve/backend/internal/auth"
	"carve/backend/internal/config"
	"carve/backend/internal/store"
	"carve/backend/internal/worker"
)

func main() {
	cfg, err := config.Load()
	if err != nil {
		log.Fatalf("config: %v", err)
	}

	ctx := context.Background()
	st, err := store.New(ctx, cfg.DatabaseURL)
	if err != nil {
		log.Fatalf("store: %v", err)
	}
	defer st.Close()

	if err := st.Migrate(ctx); err != nil {
		log.Fatalf("migrate: %v", err)
	}
	log.Println("migrations applied")

	if err := os.MkdirAll(cfg.MediaDir, 0o755); err != nil {
		log.Fatalf("media dir: %v", err)
	}

	// In demo mode, provision a single shared demo user up front so the
	// auth-disabled middleware can resolve every request to it.
	var demoUser store.User
	if cfg.AuthDisabled {
		demoUser, err = provisionDemoUser(ctx, st)
		if err != nil {
			log.Fatalf("demo user: %v", err)
		}
		log.Printf("auth disabled: serving as demo user %s (%s)", demoUser.Email, demoUser.ID)
	}

	wk := worker.New(cfg.WorkerURL, &http.Client{})
	handler := api.NewServer(cfg, st, wk, demoUser)

	srv := &http.Server{
		Addr:              ":" + cfg.Port,
		Handler:           handler,
		ReadHeaderTimeout: 10 * time.Second,
	}

	go func() {
		log.Printf("Carve backend listening on :%s", cfg.Port)
		if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("server: %v", err)
		}
	}()

	stop := make(chan os.Signal, 1)
	signal.Notify(stop, os.Interrupt, syscall.SIGTERM)
	<-stop

	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		log.Printf("shutdown: %v", err)
	}
	log.Println("backend stopped")
}

// demoEmail is the fixed account used for the shared demo workspace.
const demoEmail = "demo@carve.local"

// provisionDemoUser ensures the demo user exists, creating it with a random
// bcrypt password hash (the password is never used — demo mode skips login).
func provisionDemoUser(ctx context.Context, st *store.Store) (store.User, error) {
	buf := make([]byte, 32)
	if _, err := rand.Read(buf); err != nil {
		return store.User{}, err
	}
	hash, err := auth.HashPassword(hex.EncodeToString(buf))
	if err != nil {
		return store.User{}, err
	}
	return st.EnsureUser(ctx, demoEmail, hash)
}
