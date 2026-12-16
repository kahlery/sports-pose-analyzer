// Package store wraps PostgreSQL access (pgxpool) and owns the schema
// migrations the backend applies on startup.
package store

import (
	"context"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

//go:embed migrations/*.sql
var migrationsFS embed.FS

// Store is a thin data-access layer over a pgx connection pool.
type Store struct {
	pool *pgxpool.Pool
}

// New opens a connection pool against databaseURL and verifies connectivity.
func New(ctx context.Context, databaseURL string) (*Store, error) {
	pool, err := pgxpool.New(ctx, databaseURL)
	if err != nil {
		return nil, fmt.Errorf("connect pool: %w", err)
	}
	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, fmt.Errorf("ping: %w", err)
	}
	return &Store{pool: pool}, nil
}

// Close releases the pool.
func (s *Store) Close() { s.pool.Close() }

// Migrate applies every embedded .sql migration not yet recorded, in order,
// each inside its own transaction. It is safe to call on every startup.
func (s *Store) Migrate(ctx context.Context) error {
	_, err := s.pool.Exec(ctx, `
		CREATE TABLE IF NOT EXISTS schema_migrations (
			version    text PRIMARY KEY,
			applied_at timestamptz NOT NULL DEFAULT now()
		)`)
	if err != nil {
		return fmt.Errorf("create schema_migrations: %w", err)
	}

	entries, err := migrationsFS.ReadDir("migrations")
	if err != nil {
		return err
	}
	names := make([]string, 0, len(entries))
	for _, e := range entries {
		if !e.IsDir() {
			names = append(names, e.Name())
		}
	}
	sort.Strings(names)

	for _, name := range names {
		var exists bool
		if err := s.pool.QueryRow(ctx,
			`SELECT EXISTS(SELECT 1 FROM schema_migrations WHERE version = $1)`,
			name).Scan(&exists); err != nil {
			return err
		}
		if exists {
			continue
		}
		sqlBytes, err := migrationsFS.ReadFile("migrations/" + name)
		if err != nil {
			return err
		}
		tx, err := s.pool.Begin(ctx)
		if err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, string(sqlBytes)); err != nil {
			_ = tx.Rollback(ctx)
			return fmt.Errorf("apply migration %s: %w", name, err)
		}
		if _, err := tx.Exec(ctx,
			`INSERT INTO schema_migrations (version) VALUES ($1)`, name); err != nil {
			_ = tx.Rollback(ctx)
			return err
		}
		if err := tx.Commit(ctx); err != nil {
			return err
		}
	}
	return nil
}

// ---- Models -------------------------------------------------------------

// User is a registered account.
type User struct {
	ID    string `json:"id"`
	Email string `json:"email"`
}

// Analysis is the result block returned on a video detail.
type Analysis struct {
	Summary       json.RawMessage `json:"summary"`
	FPS           *float64        `json:"fps"`
	Frames        *int            `json:"frames"`
	AnnotatedName *string         `json:"annotatedName"`
}

// Video is the API representation of an uploaded clip.
type Video struct {
	ID           string    `json:"id"`
	OriginalName string    `json:"originalName"`
	Status       string    `json:"status"`
	CreatedAt    time.Time `json:"createdAt"`
	HasAnalysis  bool      `json:"hasAnalysis,omitempty"`
	Analysis     *Analysis `json:"analysis,omitempty"`
}

// ErrNotFound is returned when a row is absent or not owned by the caller.
var ErrNotFound = errors.New("not found")

// ErrDuplicateEmail is returned when registering an email already in use.
var ErrDuplicateEmail = errors.New("email already registered")

// ---- Users --------------------------------------------------------------

// CreateUser inserts a new user and returns it.
func (s *Store) CreateUser(ctx context.Context, email, passwordHash string) (User, error) {
	var u User
	err := s.pool.QueryRow(ctx,
		`INSERT INTO users (email, password_hash) VALUES ($1, $2)
		 RETURNING id, email`, email, passwordHash).Scan(&u.ID, &u.Email)
	if err != nil {
		if isUniqueViolation(err) {
			return User{}, ErrDuplicateEmail
		}
		return User{}, err
	}
	return u, nil
}

// EnsureUser returns the user with the given email, creating it with the
// provided password hash if it does not exist. Used to provision the demo
// user in auth-disabled mode.
func (s *Store) EnsureUser(ctx context.Context, email, passwordHash string) (User, error) {
	var u User
	err := s.pool.QueryRow(ctx,
		`INSERT INTO users (email, password_hash) VALUES ($1, $2)
		 ON CONFLICT (email) DO UPDATE SET email = EXCLUDED.email
		 RETURNING id, email`, email, passwordHash).Scan(&u.ID, &u.Email)
	return u, err
}

// GetUserByEmail returns the user and stored password hash for login.
func (s *Store) GetUserByEmail(ctx context.Context, email string) (User, string, error) {
	var u User
	var hash string
	err := s.pool.QueryRow(ctx,
		`SELECT id, email, password_hash FROM users WHERE email = $1`, email).
		Scan(&u.ID, &u.Email, &hash)
	if errors.Is(err, pgx.ErrNoRows) {
		return User{}, "", ErrNotFound
	}
	if err != nil {
		return User{}, "", err
	}
	return u, hash, nil
}

// GetUserByID returns a user by id.
func (s *Store) GetUserByID(ctx context.Context, id string) (User, error) {
	var u User
	err := s.pool.QueryRow(ctx,
		`SELECT id, email FROM users WHERE id = $1`, id).Scan(&u.ID, &u.Email)
	if errors.Is(err, pgx.ErrNoRows) {
		return User{}, ErrNotFound
	}
	if err != nil {
		return User{}, err
	}
	return u, nil
}

// ---- Videos -------------------------------------------------------------

// CreateVideo inserts a new video row (status 'uploaded').
func (s *Store) CreateVideo(ctx context.Context, userID, originalName, storedName string) (Video, error) {
	var v Video
	err := s.pool.QueryRow(ctx,
		`INSERT INTO videos (user_id, original_name, stored_name)
		 VALUES ($1, $2, $3)
		 RETURNING id, original_name, status, created_at`,
		userID, originalName, storedName).
		Scan(&v.ID, &v.OriginalName, &v.Status, &v.CreatedAt)
	return v, err
}

// StoredName returns the on-disk filename for a video owned by userID.
func (s *Store) StoredName(ctx context.Context, id, userID string) (string, error) {
	var name string
	err := s.pool.QueryRow(ctx,
		`SELECT stored_name FROM videos WHERE id = $1 AND user_id = $2`,
		id, userID).Scan(&name)
	if errors.Is(err, pgx.ErrNoRows) {
		return "", ErrNotFound
	}
	return name, err
}

// SetVideoStatus updates a video's status and (optionally) its error text.
func (s *Store) SetVideoStatus(ctx context.Context, id, status, errText string) error {
	_, err := s.pool.Exec(ctx,
		`UPDATE videos SET status = $2, error = NULLIF($3, '') WHERE id = $1`,
		id, status, errText)
	return err
}

// CreateAnalysis inserts the analysis row for a finished video.
func (s *Store) CreateAnalysis(ctx context.Context, videoID string, summary json.RawMessage, annotatedName string, fps float64, frames int) error {
	_, err := s.pool.Exec(ctx,
		`INSERT INTO analyses (video_id, summary, annotated_name, fps, frames)
		 VALUES ($1, $2, $3, $4, $5)`,
		videoID, summary, annotatedName, fps, frames)
	return err
}

// ListVideos returns the caller's videos, newest first, each flagged with
// whether an analysis row exists.
func (s *Store) ListVideos(ctx context.Context, userID string) ([]Video, error) {
	rows, err := s.pool.Query(ctx,
		`SELECT v.id, v.original_name, v.status, v.created_at,
		        (a.video_id IS NOT NULL) AS has_analysis
		 FROM videos v
		 LEFT JOIN analyses a ON a.video_id = v.id
		 WHERE v.user_id = $1
		 ORDER BY v.created_at DESC`, userID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()

	out := make([]Video, 0)
	for rows.Next() {
		var v Video
		if err := rows.Scan(&v.ID, &v.OriginalName, &v.Status, &v.CreatedAt, &v.HasAnalysis); err != nil {
			return nil, err
		}
		out = append(out, v)
	}
	return out, rows.Err()
}

// GetVideo returns a single video owned by userID, with its analysis (if any).
func (s *Store) GetVideo(ctx context.Context, id, userID string) (Video, error) {
	var v Video
	var summary []byte
	var annotatedName *string
	var fps *float64
	var frames *int

	err := s.pool.QueryRow(ctx,
		`SELECT v.id, v.original_name, v.status, v.created_at,
		        a.summary, a.annotated_name, a.fps, a.frames
		 FROM videos v
		 LEFT JOIN analyses a ON a.video_id = v.id
		 WHERE v.id = $1 AND v.user_id = $2`, id, userID).
		Scan(&v.ID, &v.OriginalName, &v.Status, &v.CreatedAt,
			&summary, &annotatedName, &fps, &frames)
	if errors.Is(err, pgx.ErrNoRows) {
		return Video{}, ErrNotFound
	}
	if err != nil {
		return Video{}, err
	}

	if summary != nil {
		v.Analysis = &Analysis{
			Summary:       json.RawMessage(summary),
			FPS:           fps,
			Frames:        frames,
			AnnotatedName: annotatedName,
		}
	}
	return v, nil
}
