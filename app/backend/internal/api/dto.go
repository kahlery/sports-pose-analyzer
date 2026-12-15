package api

import (
	"time"

	"carve/backend/internal/store"
)

// videoListItem is the shape returned by GET /api/videos (one per row).
type videoListItem struct {
	ID           string    `json:"id"`
	OriginalName string    `json:"originalName"`
	Status       string    `json:"status"`
	CreatedAt    time.Time `json:"createdAt"`
	HasAnalysis  bool      `json:"hasAnalysis"`
}

// videoDetail is the shape returned by POST /api/videos and
// GET /api/videos/{id}. `analysis` is always present (null until done).
type videoDetail struct {
	ID           string          `json:"id"`
	OriginalName string          `json:"originalName"`
	Status       string          `json:"status"`
	CreatedAt    time.Time       `json:"createdAt"`
	Analysis     *store.Analysis `json:"analysis"`
}

func toListItem(v store.Video) videoListItem {
	return videoListItem{
		ID:           v.ID,
		OriginalName: v.OriginalName,
		Status:       v.Status,
		CreatedAt:    v.CreatedAt,
		HasAnalysis:  v.HasAnalysis,
	}
}

func toDetail(v store.Video) videoDetail {
	return videoDetail{
		ID:           v.ID,
		OriginalName: v.OriginalName,
		Status:       v.Status,
		CreatedAt:    v.CreatedAt,
		Analysis:     v.Analysis,
	}
}
