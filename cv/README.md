# `cv/` — Computer Vision Module

> **Status:** Skeleton ready — modular CV pipeline migration and refactoring is scheduled for Phase 2 (see [docs/ROADMAP.md](../docs/ROADMAP.md)).

## Planned Responsibilities

- **Object Detection**: Player, goalkeeper, referee, and small-object ball detection (`InferenceSlicer` + YOLO).
- **Pitch Keypoint Detection & Homography**: 2D pitch plane projection via `ViewTransformer`.
- **Team Classification**: Visual embedding (`CLIP`) + HSV color histogram + UMAP + KMeans clustering.
- **Multi-Object Tracking**: Separate per-team `ByteTrack` trackers + Kalman-filtered ball tracking.
- **Data Extraction**: Real-world 2D pitch positions, speeds, and structured CSV export for the `ml/` module.

## Model Weights

Model weight files (`.pt`, `.onnx`, etc.) are intentionally excluded from Git. See [models/README.md](models/README.md) for expected filenames and placement.
