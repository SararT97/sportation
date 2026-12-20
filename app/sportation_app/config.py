"""Workspace path configuration for the Sportation Match Analyzer server."""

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


@dataclass
class AppSettings:
    """Resolved local directories for jobs, club customization, and model weights."""

    workspace_dir: Path
    jobs_dir: Path
    club_dir: Path
    models_dir: Path
    host: str = "127.0.0.1"
    port: int = 8000

    @classmethod
    def from_env(cls, workspace_dir: Optional[str | Path] = None) -> "AppSettings":
        repo_root = Path(__file__).resolve().parents[2]
        ws = Path(
            workspace_dir
            or os.getenv("SPORTATION_WORKSPACE_DIR")
            or repo_root / "outputs" / "workspace"
        )
        models = Path(os.getenv("SPORTATION_MODELS_DIR") or repo_root / "cv" / "models")
        jobs = ws / "jobs"
        club = ws / "club"
        jobs.mkdir(parents=True, exist_ok=True)
        club.mkdir(parents=True, exist_ok=True)
        models.mkdir(parents=True, exist_ok=True)
        return cls(
            workspace_dir=ws,
            jobs_dir=jobs,
            club_dir=club,
            models_dir=models,
            host=os.getenv("SPORTATION_HOST", "127.0.0.1"),
            port=int(os.getenv("SPORTATION_PORT", "8000")),
        )
