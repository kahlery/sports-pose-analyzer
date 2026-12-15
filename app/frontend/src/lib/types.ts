// API types mirroring the Carve backend contract (camelCase JSON).

export type VideoStatus = 'uploaded' | 'processing' | 'done' | 'error';

export interface User {
	id: string;
	email: string;
}

export interface AuthResponse {
	token: string;
	user: User;
}

export interface VideoListItem {
	id: string;
	originalName: string;
	status: VideoStatus;
	createdAt: string;
	hasAnalysis: boolean;
}

export interface JointMetric {
	min_deg: number;
	max_deg: number;
	mean_deg: number;
	range_of_motion_deg: number;
	reps: number;
	cadence_per_min: number;
	valid_frames: number;
}

export interface EdgeAngle {
	min_deg: number;
	max_deg: number;
	mean_deg: number;
}

export interface SkiSummary {
	edge_angle: EdgeAngle;
	knee_flexion_mean_deg: number;
	hip_flexion_mean_deg: number;
	symmetry_index: number; // 0..1
	stance_width_px_mean: number;
	balance_offset_px_mean: number;
	turns: number;
}

export interface Summary {
	ski: SkiSummary;
	joints: Record<string, JointMetric>;
}

export interface Analysis {
	summary: Summary;
	fps: number | null;
	frames: number | null;
	annotatedName: string | null;
}

export interface VideoDetail {
	id: string;
	originalName: string;
	status: VideoStatus;
	createdAt: string;
	analysis: Analysis | null;
}
