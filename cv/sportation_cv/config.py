"""Configuration dataclasses and environment loading for Sportation CV."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# Default object class IDs produced by the Sportation player detector
GOALKEEPER_CLASS_ID = 0
PLAYER_CLASS_ID = 1
REFEREE_CLASS_ID = 2

# Standardized tracking CSV team/entity identifiers (shared contract with ml/)
TEAM_A_ID = 0
TEAM_B_ID = 1
BALL_ENTITY_ID = -1
TEAM_A_GK_ID = -2
TEAM_B_GK_ID = -3
REFEREE_ENTITY_ID = -4

DEFAULT_CLIP_MODEL = "openai/clip-vit-base-patch32"

DEFAULT_COLORS = [
    "#6CABDD",  # 0: Team A (sky blue)
    "#DB0007",  # 1: Team B (red)
    "#000000",  # 2: Team A Goalkeeper (black)
    "#FF4500",  # 3: Team B Goalkeeper (orange)
    "#FFD700",  # 4: Referee (yellow)
]


class Mode(str, Enum):
    """Supported execution modes for Sportation CV."""

    PITCH_DETECTION = "PITCH_DETECTION"
    PLAYER_DETECTION = "PLAYER_DETECTION"
    BALL_DETECTION = "BALL_DETECTION"
    PLAYER_TRACKING = "PLAYER_TRACKING"
    TEAM_CLASSIFICATION = "TEAM_CLASSIFICATION"
    RADAR = "RADAR"
    FULL_ANALYSIS = "FULL_ANALYSIS"


@dataclass
class ModelPaths:
    """Paths to YOLO detection weights (resolved from CLI args or environment)."""

    player_model: Path
    pitch_model: Optional[Path] = None
    ball_model: Optional[Path] = None
    clip_model: str = DEFAULT_CLIP_MODEL

    @classmethod
    def from_env(cls, models_dir: Optional[str | Path] = None) -> "ModelPaths":
        """Build ModelPaths from environment variables with sensible relative defaults."""
        base = Path(
            models_dir
            or os.getenv("SPORTATION_MODELS_DIR")
            or Path(__file__).resolve().parents[1] / "models"
        )

        def _resolve(env_key: str, default_name: str) -> Path:
            raw = os.getenv(env_key, default_name).strip()
            candidate = Path(raw)
            return candidate if candidate.is_absolute() or candidate.exists() else base / candidate

        return cls(
            player_model=_resolve("SPORTATION_PLAYER_MODEL", "player_detection.pt"),
            pitch_model=_resolve("SPORTATION_PITCH_MODEL", "pitch_keypoint_detection.pt"),
            ball_model=_resolve("SPORTATION_BALL_MODEL", "ball_detection.pt"),
            clip_model=os.getenv("SPORTATION_CLIP_MODEL", DEFAULT_CLIP_MODEL),
        )


@dataclass
class PipelineOptions:
    """Feature toggles controlling which stages and overlays run during analysis."""

    ball_detection: bool = True
    homography_transform: bool = True
    stable_jersey_ids: bool = True
    show_speed: bool = True
    show_distance: bool = True
    show_radar: bool = True
    save_analytics_tracks: bool = True
    save_video: bool = True
    stride: int = 1
    crop_stride: int = 60
    sample_rate_tracks: int = 1
    display_refresh_frames: int = 10
    player_imgsz: int = 1280
    pitch_imgsz: int = 640
    ball_imgsz: int = 640
    ball_conf: float = 0.6
    pitch_conf: float = 0.5
    max_ids_per_team: int = 12
    prefer_tensorrt: bool = True
    team_colors: list[str] = field(default_factory=lambda: list(DEFAULT_COLORS))
    # Analyze only a time window of the source video (seconds). None = until the end.
    start_sec: float = 0.0
    end_sec: Optional[float] = None
    # When True, cluster 0/1 are re-ordered so they match team_colors[0]/[1] (jersey colors).
    match_team_colors: bool = False
    # Optional output locations for per-player thumbnails and a live preview frame.
    thumbnails_dir: Optional[str] = None
    preview_path: Optional[str] = None
    preview_interval_sec: float = 1.0
    preview_width: int = 640
    # Real stadium pitch dimensions in meters (FIFA default: 105m x 68m; e.g. Anfield 101x68, Stamford Bridge 103x67)
    pitch_length_m: float = 105.0
    pitch_width_m: float = 68.0


def resolve_device(requested: Optional[str] = None) -> str:
    """Resolve compute device ('cuda', 'mps', or 'cpu') with safe auto-detection."""
    choice = (requested or os.getenv("SPORTATION_DEVICE") or "auto").strip().lower()
    if choice != "auto":
        return choice
    try:
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except ImportError:
        pass
    return "cpu"
