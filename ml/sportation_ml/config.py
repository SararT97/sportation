"""Configuration and shared constants for Sportation ML & Tactical Analytics."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# Standard FIFA pitch dimensions in centimeters (shared contract with cv/)
PITCH_LENGTH_CM = 10500.0
PITCH_WIDTH_CM = 6800.0

BALL_TRACKER_ID = -1
TEAM_A_ID = 0
TEAM_B_ID = 1

REQUIRED_TRACKING_COLUMNS = {"frame", "team_id", "tracker_id", "position_x", "position_y"}


@dataclass
class MLPipelineOptions:
    """Controls which analytics stages and charts run during `analyze_match_csv`."""

    fps: float = 25.0
    run_id_stabilization: bool = False
    smooth_trajectories: bool = True
    smoothing_window: int = 5
    possession_distance_threshold_cm: float = 200.0
    pass_distance_threshold_cm: float = 100.0
    # Second-based thresholds (FPS-independent across 25/30/50 fps & any stride)
    shot_cross_speed_threshold_m_per_s: float = 30.0
    defensive_transition_wait_seconds: float = 8.0
    # Legacy frame-based overrides (honored when explicitly set by caller)
    shot_cross_speed_threshold_cm_per_frame: Optional[float] = None
    defensive_transition_wait_frames: Optional[int] = None
    # Optional manual attack direction override (None = auto-detect from GK/backline)
    team_0_attacks_right: Optional[bool] = None
    heatmap_stride: int = 10
    expansion_factor: float = 1.4
    generate_charts: bool = True
    generate_interactive_data: bool = True
    team_0_name: str = "Team A"
    team_1_name: str = "Team B"
    team_0_color: str = "#38BDF8"
    team_1_color: str = "#EF4444"
    field_image_path: Optional[Path] = None
    # Real stadium pitch dimensions in cm (defaults to FIFA standard 10500 x 6800 cm)
    pitch_length_cm: float = PITCH_LENGTH_CM
    pitch_width_cm: float = PITCH_WIDTH_CM
    stadium_name: Optional[str] = None

    def resolved_shot_speed_cm_per_frame(self) -> float:
        """Convert m/s shot/cross threshold to cm/frame for the active FPS."""
        if self.shot_cross_speed_threshold_cm_per_frame is not None:
            return float(self.shot_cross_speed_threshold_cm_per_frame)
        return (float(self.shot_cross_speed_threshold_m_per_s) * 100.0) / max(float(self.fps), 1e-6)

    def resolved_transition_wait_frames(self) -> int:
        """Convert transition wait window (seconds) to frames for the active FPS."""
        if self.defensive_transition_wait_frames is not None:
            return max(1, int(self.defensive_transition_wait_frames))
        return max(1, int(round(float(self.defensive_transition_wait_seconds) * max(float(self.fps), 1e-6))))


def resolve_results_dir(custom_dir: Optional[str | Path] = None) -> Path:
    """Resolve optional season/league CSV directory for RAG from args or environment."""
    raw = custom_dir or os.getenv("SPORTATION_RESULTS_DIR")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parents[1] / "result_csv"
