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
    shot_cross_speed_threshold_cm_per_frame: float = 120.0
    defensive_transition_wait_frames: int = 200
    heatmap_stride: int = 10
    expansion_factor: float = 1.4
    generate_charts: bool = True
    team_0_name: str = "Team A"
    team_1_name: str = "Team B"
    team_0_color: str = "#38BDF8"
    team_1_color: str = "#EF4444"
    field_image_path: Optional[Path] = None


def resolve_results_dir(custom_dir: Optional[str | Path] = None) -> Path:
    """Resolve optional season/league CSV directory for RAG from args or environment."""
    raw = custom_dir or os.getenv("SPORTATION_RESULTS_DIR")
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parents[1] / "result_csv"
