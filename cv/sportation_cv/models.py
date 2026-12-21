"""Model weight discovery, validation, and release download utilities."""

from __future__ import annotations

import shutil
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .config import ModelPaths

DEFAULT_RELEASE_BASE_URL = (
    "https://github.com/SararT97/sportation/releases/download/v0.1.0-models"
)

DEFAULT_MODEL_ASSETS: Dict[str, str] = {
    "player": "player_detection.pt",
    "pitch": "pitch_keypoint_detection.pt",
    "ball": "ball_detection.pt",
}


@dataclass
class ModelStatus:
    """Validation status for a single YOLO model slot."""

    role: str
    path: Path
    exists: bool
    size_mb: float = 0.0
    required: bool = True
    engine_path: Optional[Path] = None
    engine_exists: bool = False


def check_models(model_paths: Optional[ModelPaths] = None) -> List[ModelStatus]:
    """Check whether expected YOLO weight files (and optional TensorRT engines) exist on disk."""
    paths = model_paths or ModelPaths.from_env()
    entries = [
        ("player", paths.player_model, True),
        ("pitch", paths.pitch_model, False),
        ("ball", paths.ball_model, False),
    ]
    statuses: List[ModelStatus] = []
    for role, path, required in entries:
        if path is None:
            statuses.append(
                ModelStatus(role=role, path=Path(""), exists=False, size_mb=0.0, required=required)
            )
            continue
        exists = path.is_file()
        size_mb = (path.stat().st_size / (1024 * 1024)) if exists else 0.0
        engine_path = path.with_suffix(".engine")
        engine_exists = engine_path.is_file() and engine_path.stat().st_size > 0
        statuses.append(
            ModelStatus(
                role=role,
                path=path,
                exists=exists,
                size_mb=round(size_mb, 2),
                required=required,
                engine_path=engine_path,
                engine_exists=engine_exists,
            )
        )
    return statuses


def download_model_file(
    url: str,
    destination: Path,
    overwrite: bool = False,
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> Path:
    """Download a model weight file over HTTPS atomically using a `.part` temp file."""
    if not url.startswith("https://"):
        raise ValueError("Only HTTPS URLs are permitted for model downloads.")

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not overwrite:
        return destination

    tmp_path = destination.with_suffix(destination.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Sportation-CV/0.1"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(tmp_path, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            downloaded = 0
            chunk_size = 1024 * 1024
            while True:
                chunk = resp.read(chunk_size)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if progress_callback is not None:
                    progress_callback(downloaded, total)
        shutil.move(str(tmp_path), str(destination))
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return destination


def download_default_models(
    target_dir: str | Path,
    base_url: str = DEFAULT_RELEASE_BASE_URL,
    overwrite: bool = False,
    progress_callback: Optional[Callable[[str, int, int], None]] = None,
) -> Dict[str, Path]:
    """Download the standard Sportation CV model weights from GitHub Releases."""
    dest_dir = Path(target_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    downloaded: Dict[str, Path] = {}
    clean_base = base_url.rstrip("/")

    for role, filename in DEFAULT_MODEL_ASSETS.items():
        url = f"{clean_base}/{filename}"
        dest = dest_dir / filename
        cb = (
            (lambda cur, tot, r=role: progress_callback(r, cur, tot))
            if progress_callback is not None
            else None
        )
        downloaded[role] = download_model_file(url, dest, overwrite=overwrite, progress_callback=cb)

    return downloaded
