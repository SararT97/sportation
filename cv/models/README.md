# `cv/models/` — Local Model Weights Directory

Model weight files (`*.pt`, `*.pth`, `*.onnx`, `*.weights`) are excluded via `.gitignore` because they exceed GitHub's file size limits and should not be stored in Git history.

## Expected Weights (Local Placement)

Place your trained or downloaded weights in this directory (or point `SPORTATION_MODELS_DIR` in `.env` to your local models folder):

| Role | Environment Variable | Description |
| :--- | :--- | :--- |
| Player / GK / Referee Detection | `SPORTATION_PLAYER_MODEL` | YOLO object detector for players, goalkeepers, and referees |
| Pitch Keypoint Detection | `SPORTATION_PITCH_MODEL` | YOLO keypoint detector for pitch lines and corners (homography) |
| Ball Detection | `SPORTATION_BALL_MODEL` | YOLO detector optimized for small ball detection |

> **Note:** This repository does not distribute copyrighted video datasets or third-party broadcast frames. Users are responsible for complying with the licenses of any pretrained or custom-trained weights they use (including Ultralytics AGPL-3.0).
