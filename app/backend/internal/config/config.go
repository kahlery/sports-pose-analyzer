// Package config loads the backend configuration from the environment.
package config

import (
	"fmt"
	"os"
)

// Config holds every runtime setting the backend needs.
type Config struct {
	DatabaseURL    string
	JWTSecret      string
	WorkerURL      string
	MediaDir       string
	FrontendOrigin string
	Port           string
}

// Load reads configuration from environment variables, applying sensible
// defaults for local development. DATABASE_URL and JWT_SECRET are required.
func Load() (*Config, error) {
	c := &Config{
		DatabaseURL:    os.Getenv("DATABASE_URL"),
		JWTSecret:      os.Getenv("JWT_SECRET"),
		WorkerURL:      envOr("WORKER_URL", "http://localhost:9000"),
		MediaDir:       envOr("MEDIA_DIR", "./media"),
		FrontendOrigin: envOr("FRONTEND_ORIGIN", "http://localhost:5173"),
		Port:           envOr("PORT", "8080"),
	}
	if c.DatabaseURL == "" {
		return nil, fmt.Errorf("DATABASE_URL is required")
	}
	if c.JWTSecret == "" {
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
