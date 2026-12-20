# `app/` — Sportation Match Analyzer (Web & Desktop Application)

Local FastAPI backend and zero-build dark-mode sports analytics UI connecting `sportation_cv` and `sportation_ml` into a club-ready match analysis studio.

## Key Capabilities

- **3 Analysis Modes**:
  1. **Match Video Upload (CV → ML)**: Upload `.mp4` or select a local video path, configure options (ball tracking, homography, 2D radar, stride, custom `.pt` weights), and track real-time job progress.
  2. **Tracking CSV Upload (ML Only — No GPU Required)**: Instant physical & tactical analytics from any standardized tracking CSV.
  3. **One-Click Sample Match Demo**: Generate synthetic tracking data and explore the complete dashboard in seconds.
- **Club Personalization Studio**:
  - Upload your club's own logo, club name, and primary/secondary brand colors (stored strictly locally in `outputs/workspace/club/`).
  - Manage your club's teams and player rosters (jersey number, name, position).
  - Map CV Tracker IDs (`#1..12`) directly to your real squad players inside every match report.
- **Interactive Match Dashboard**:
  - Real KPI cards (possession, team running distance, pass accuracy, shots/crosses)
  - Range-streaming annotated match video player with timestamped tactical markers
  - High-resolution tactical chart gallery (heatmaps, featured player heatmaps, pass maps, passing networks, average positions, running distances, pass zones, defensive transitions) with fullscreen lightbox
  - Sortable/filterable player performance table + CSV/JSON exports
  - Tactical Q&A Assistant (offline local analytics engine + optional Gemini / OpenAI via `.env`)

## Launch

```bash
# Browser mode (default http://127.0.0.1:8000)
sportation-app

# Native desktop window mode (requires `pip install pywebview`)
sportation-app --desktop

# Club LAN mode (accessible by coaching staff tablets/laptops on the same Wi-Fi)
sportation-app --host 0.0.0.0 --port 8000
```
