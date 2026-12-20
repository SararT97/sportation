# `cv/models/` — Local Model Weights Directory

Model weight files (`*.pt`, `*.pth`, `*.onnx`, `*.weights`) are excluded via `.gitignore` because they exceed GitHub's 100 MB Git file limit.

## Expected Model Slots

You can either download the official Sportation weights from **GitHub Releases** (`sportation-cv download-models`) or bring your own custom-trained YOLO `.pt` weights via `.env` or CLI flags (`--player-model`, `--pitch-model`, `--ball-model`):

| Role | Default Filename | Environment Variable | Model Type |
| :--- | :--- | :--- | :--- |
| Player / GK / Referee | `player_detection.pt` | `SPORTATION_PLAYER_MODEL` | YOLO detector (`goalkeeper`, `player`, `referee`) |
| Pitch Keypoints | `pitch_keypoint_detection.pt` | `SPORTATION_PITCH_MODEL` | YOLO pose/keypoint model **or** 32-class bbox keypoint model (auto-detected) |
| Ball | `ball_detection.pt` | `SPORTATION_BALL_MODEL` | YOLO detector (used with `InferenceSlicer`) |

> **Note:** Teams and researchers can swap in their own fine-tuned weights at any time without modifying code.
