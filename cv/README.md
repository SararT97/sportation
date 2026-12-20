# `cv/` — Sportation Computer Vision Module

Modular football video analysis pipeline producing annotated match video and 2D pitch coordinates for the `ml/` analytics module.

## Features

- **Object Detection (`YOLO`)**: Players, goalkeepers, referees, and sliced small-object ball detection (`InferenceSlicer`).
- **Auto-Detecting Pitch Keypoints & Homography**: Supports both native YOLO keypoint models and 32-class bounding-box keypoint detectors, with automatic last-valid-homography fallback so output videos never drop frames.
- **Unsupervised Team Classification & Smoothing**: CLIP Vision (`openai/clip-vit-base-patch32`) + HSV color histograms + UMAP + KMeans, stabilized by a sliding-window `TeamTracker`.
- **Bounded Stable Jersey IDs (`1..12` per team)**: Hungarian appearance + position re-ID (`StableIDAllocator`) sharing the CLIP backbone with `TeamClassifier` to cut VRAM usage in half.
- **Goalkeeper & Referee Separation**: Distance-based goalkeeper team resolution (`-2` Team A GK, `-3` Team B GK) and referee tagging (`-4`).
- **Physical Metrics & 2D Radar**: Real-world 2D pitch coordinates (cm), speed (cm/s), cumulative distance (m), and optional semi-transparent 2D tactical radar overlay.
- **Backend-Ready API**: Built-in `progress_callback` and `cancel_event` hooks for seamless integration with the Sportation Match Analyzer UI/API.

---

## Installation

```bash
# From the repository root:
pip install -e ./cv
# For CUDA GPU acceleration, install the matching PyTorch wheel from https://pytorch.org
```

---

## Model Weights

Place your `.pt` weights in `cv/models/` (or specify custom paths via `.env` / CLI flags):

```bash
# Check local model paths and detected compute device
sportation-cv check-models

# Or download official release weights (once published to GitHub Releases)
sportation-cv download-models --models-dir ./cv/models
```

See [models/README.md](models/README.md) for details on expected model roles and custom weight support.

---

## Usage

### Command Line

```bash
sportation-cv analyze \
  --video path/to/match.mp4 \
  --output-dir outputs/match_01 \
  --models-dir cv/models \
  --device auto
```

Optional flags: `--stride 1`, `--no-ball`, `--no-homography`, `--no-radar`, `--no-video`, `--no-csv`, `--player-model custom.pt`.

### Python API

```python
from sportation_cv import ModelPaths, PipelineOptions, analyze_video

result = analyze_video(
    source_video_path="match.mp4",
    output_dir="outputs/match_01",
    model_paths=ModelPaths.from_env("cv/models"),
    device="auto",
    options=PipelineOptions(show_radar=True, save_analytics_tracks=True, save_video=True),
)
print(result.output_csv, result.output_video)
```

---

## Output Tracking CSV Schema (CV → ML Contract)

| Column | Type | Description |
| :--- | :--- | :--- |
| `frame` | `int` | 0-based processed frame index |
| `team_id` | `int` | `0` Team A, `1` Team B, `-1` Ball, `-2` Team A GK, `-3` Team B GK, `-4` Referee |
| `tracker_id` | `int` | Stable jersey ID (`1..12` per team for outfield players), or entity ID for GK/Ref/Ball |
| `position_x`, `position_y` | `float` | Homography-projected 2D pitch coordinates in centimeters (`10500 x 6800`) |
| `speed` | `float` | Instantaneous real-world speed in `cm/s` (`* 0.036` for `km/h`) |
