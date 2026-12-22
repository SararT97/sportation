<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.png" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/logo-light.png" />
    <img src="docs/assets/logo-dark.png" alt="Sportation Logo" width="360" />
  </picture>
</p>

<h3 align="center">
  Open-Source Football Computer Vision, Machine Learning &amp; Match Analyzer Studio
</h3>

<p align="center">
  🇬🇧 <strong>English</strong> &nbsp;|&nbsp; 🇹🇷 <a href="README.tr.md">Türkçe</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue.svg" alt="License: AGPL-3.0"></a>
  <a href="https://github.com/SararT97/sportation/actions/workflows/ci.yml"><img src="https://github.com/SararT97/sportation/actions/workflows/ci.yml/badge.svg" alt="CI Checks"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-Welcome-brightgreen.svg" alt="PRs Welcome"></a>
  <a href="#quick-installation"><img src="https://img.shields.io/badge/Setup-Windows%20%7C%20macOS%20%7C%20Linux%20%7C%20Docker-528dff.svg" alt="Setup"></a>
  <a href="#visual-showcase"><img src="https://img.shields.io/badge/RTX%204090-26%2B%20FPS%20TensorRT%20FP16-51d9c1.svg" alt="TensorRT FP16 Speed"></a>
</p>

---

<p align="center">
  <img src="docs/assets/cv_tracking_demo.gif" alt="Sportation Live Computer Vision Tracking & Tactical Radar Demo" width="820" />
  <br />
  <em>Real-time player, goalkeeper, referee &amp; ball tracking, stable 1–12 jersey IDs, speed/distance estimation, and 2D tactical radar projection.</em>
</p>

---

## Why Sportation?

**Sportation** turns raw football match footage into actionable physical and tactical intelligence—running **100% locally on your club's own computer or GPU server** so match footage, squad rosters, and club branding stay completely private.

- **Real-Time Computer Vision Engine (`cv/`)**: Detects players, goalkeepers, referees, ball (Kalman-guided ROI + zero-loss `InferenceSlicer` fallback), and 32 pitch keypoints calibrated to **real stadium pitch dimensions** (e.g., Anfield `101×68 m`, Stamford Bridge `103×67 m`, Craven Cottage `100×65 m`, RAMS Park `105×68 m`). Uses TensorRT FP16 + single-pass cached CLIP Vision + Lab jersey color matching (`TeamTracker`) + bounded `1..12` `StableIDAllocator` + NVENC H.264 — running at **26+ FPS (faster than real-time 1080p `stride=1`)** on an RTX 4090.
- **Machine Learning & Tactical Analytics (`ml/`)**: Computes stadium-calibrated running distances, 5 speed zones & sprint counts, possession momentum timelines, automatic goalkeeper attack-direction detection, weighted passing networks, pass zone thirds, team width/depth/compactness (convex hull m²) & defensive line height, shots & crosses, and natural-language tactical Q&A.
- **Club-Ready Match Analyzer Studio (`app/`)**:
  - **Club Mode & Live Club Hub (`#/hub`)** or **Free Multi-Team Analyst Mode**: Pick your club on first launch to auto-apply club colors, load live league standings, full 34–38 matchweek fixtures with **1-click fixture video upload**, and weekly analyzed performance trends.
  - **Live Squad Rosters & Tracker ID Mapping**: Auto-fetches official squads from the web (cached locally with `↻ Update` & `+ Add Player Manually`) and pairs them with real player crop thumbnails.
  - **Built-in Stadiums & Pitch Dimensions Manager**: 98+ preloaded stadiums (including verified TFF & Premier League dimensions) plus full in-app Add / Edit / Delete support for training grounds and lower-division pitches.

---

## Visual Showcase

### Match Analyzer Studio — Live Application Interface

<p align="center">
  <img src="docs/assets/ui/tactical_replay.png" alt="Sportation 2D Tactical Replay Synced with Broadcast Video" width="920" />
  <br />
  <strong>Video-Synced 2D Tactical Replay</strong> — <em>Annotated broadcast footage side-by-side with an interactive stadium-calibrated 2D pitch featuring convex hulls, dashed defensive lines, motion trails, pass arrows, and clickable player profiles.</em>
</p>

<table>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/match_overview.png" alt="Match Dashboard Overview" width="100%" />
      <br />
      <strong>Match Dashboard Overview</strong><br />
      <sub>Real-time KPIs, clickable Possession Momentum Timeline, Team Tactical Shape Averages, stadium calibration badge, and 1-click PDF/JSON/CSV export.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/club_hub.png" alt="Club Hub with Live League Standings and Matchweek Fixtures" width="100%" />
      <br />
      <strong>Live Club Hub &amp; Matchweek Tracker</strong><br />
      <sub>Automatic club theme, live league standings, home stadium dimensions, and 1-click fixture-linked match video analysis across the entire season.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/interactive_charts.png" alt="Interactive Pitch Heatmaps, Pass Network and Defensive Line Chart" width="100%" />
      <br />
      <strong>Interactive Heatmaps, Pass Network &amp; Team Shape</strong><br />
      <sub>Offline Apache ECharts 5 pitch heatmaps with time-range sliders, clickable player pass networks, and minute-by-minute defensive line height.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/players_squad.png" alt="Players Table with Live Web Squad Mapping and Thumbnails" width="100%" />
      <br />
      <strong>Players, Real Crop Thumbnails &amp; Live Squad Mapping</strong><br />
      <sub>Auto-fetched club rosters mapped directly to CV Tracker IDs, paired with distance, avg/max speed, sprints, high-intensity meters, passes &amp; radar compare.</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/ui/analyze_wizard.png" alt="3-Step New Match Analysis Wizard" width="100%" />
      <br />
      <strong>3-Step Local Match Analysis Wizard</strong><br />
      <sub>Country → League → Team catalog with automatic kit-clash detection, saved stadium pitch dimensions (editable), jersey eyedropper, and quality presets.</sub>
    </td>
    <td align="center" width="50%" valign="top">
      <img src="docs/assets/coach_assistant.jpg" alt="Sportation Tactical Assistant for Coaches" width="100%" />
      <br />
      <strong>Tactical Match Assistant (Offline + Optional LLM)</strong><br />
      <sub>Query measured possession, top runners, pass accuracy, and pitch zones directly from your local match report with clickable <code>#player</code> links.</sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>High-Resolution Exportable Tactical Charts (Click to expand PNG Gallery)</strong></summary>
<br />
<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/heatmaps_top4.png" alt="Featured Players Spatial Heatmaps" width="100%" />
      <br />
      <strong>Player Spatial Heatmaps (Top 4 Featured)</strong>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/passing_network.png" alt="Team Passing Network" width="100%" />
      <br />
      <strong>Weighted Team Passing Network</strong>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/average_positions.png" alt="Average Player Positions" width="100%" />
      <br />
      <strong>Average Formation Positions</strong>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/pass_zones.png" alt="Pass Distribution by Pitch Thirds" width="100%" />
      <br />
      <strong>Successful Pass Distribution by Pitch Thirds</strong>
    </td>
  </tr>
</table>
</details>

---

## How Teams Use Sportation (3 Simple Steps)

```mermaid
flowchart LR
    S1["1. Personalize Club\nUpload Club Logo,\nKit Colors & Squad Roster"] --> S2["2. Analyze Match\nUpload Video (.mp4),\nTracking CSV or 1-Click Demo"]
    S2 --> S3["3. Review & Export\nHeatmaps, Pass Networks,\nDistances, Video Markers & Q&A"]
```

1. **Personalize Your Club (`Club & Squad Studio`)**: Upload your club crest/logo, set kit colors, and add your own teams and player rosters (`#Number`, Name, `GK/DEF/MID/FWD`). Everything stays privately in your local `outputs/workspace/`.
2. **Analyze a Match (`New Match Analysis`)**:
   - **Full Video Mode (CV → ML)**: Drop a match `.mp4` (or paste a local disk path for 2–6 GB matches) and track live frame-by-frame progress.
   - **Fast CSV Mode (No GPU Required)**: Upload any 2D tracking CSV and generate full analytics in seconds.
   - **1-Click Sample Demo**: Test the entire dashboard immediately with synthetic data—zero setup required.
3. **Explore & Map Real Players (`Match Dashboard`)**: Inspect heatmaps, passing networks, average positions, running distances, watch the annotated video with timestamped tactical markers, map CV Tracker IDs (`#1..12`) to your real squad players, and query the Tactical Q&A Assistant.

---

## Quick Installation

### Option 1 — Windows Zero-Command Double-Click Setup (Recommended for Clubs & Analysts)
1. Download this repository (**Code → Download ZIP** and extract, or `git clone https://github.com/SararT97/sportation.git`).
2. **Double-click `start_sportation.bat`** — on first launch it automatically creates `.venv`, detects your **NVIDIA GPU** (installing CUDA PyTorch automatically), installs `cv/`, `ml/`, and `app/`, downloads the official YOLO model weights (`v0.1.0-models`), and opens Sportation Match Analyzer at `http://127.0.0.1:8000`!
   - *Optional PowerShell flags:* `.\install.ps1 -LightMode` (fast CPU-only CSV/Demo setup) or `.\install.ps1 -DesktopWindow` (native desktop window).

### Option 2 — macOS / Linux Setup
```bash
git clone https://github.com/SararT97/sportation.git
cd sportation
bash ./install.sh          # or: bash ./install.sh --light --desktop
bash ./start.sh
```

### Option 3 — Developer `pip` Install
```bash
git clone https://github.com/SararT97/sportation.git
cd sportation
pip install -e ./ml -e ./app        # ML + Match Analyzer UI
pip install -e ./cv                 # Full CV pipeline (YOLO + PyTorch)
sportation-app                      # Add --desktop for native window, or --host 0.0.0.0 for club LAN
```

### Option 4 — Docker Compose
```bash
# Fast CPU mode (Match Analyzer UI + ML Analytics + CSV Upload + Sample Demo)
docker compose up --build

# Full NVIDIA GPU mode (CV Video Tracking + ML Analytics)
docker compose --profile gpu up --build
```

---

## YOLO Model Weights

Trained `.pt` model files exceed GitHub's 100 MB Git limit and are distributed separately:
- Download official Sportation weights from **GitHub Releases** via the UI (**Models & System → Download Official Models**) or CLI:
  ```bash
  sportation-cv download-models --models-dir ./cv/models
  ```
- Or use your own custom-trained `.pt` weights directly in the UI or `.env` (see [cv/models/README.md](cv/models/README.md)).
- **NVIDIA GPU Acceleration (Optional TensorRT FP16):** Compile local `.pt` weights into hardware-specific TensorRT `.engine` files (automatically picked up on CUDA):
  ```bash
  pip install tensorrt onnx onnxslim
  sportation-cv export-models --models-dir ./cv/models --format engine
  ```

---

## Repository Structure

```text
sportation/
├── .github/                # CODEOWNERS, PR/Issue templates, automated CI & pytest
├── app/                    # FastAPI backend & Sportation Match Analyzer Web/Desktop UI
├── cv/                     # sportation-cv package (YOLO, Homography, Team ID, Tracking, CLI)
├── ml/                     # sportation-ml package (Distances, Passes, Heatmaps, Q&A, CLI)
├── docs/                   # Architecture, roadmap & README visual showcase assets
├── install.ps1 / install.sh
├── start_sportation.bat / start.sh
├── Dockerfile & docker-compose.yml
├── .env.example            # Optional API keys & custom model path template
├── CONTRIBUTING.md         # Fork -> Branch -> PR contribution guide
├── LICENSE                 # GNU AGPL-3.0 License
├── README.md               # English documentation (default)
└── README.tr.md            # Turkish documentation
```

---

## Data, Media & Third-Party License Notice

- **No Copyrighted Broadcast Footage or Datasets Included:** This repository does **not** distribute raw match videos, extracted video datasets, or third-party club rosters. All user-uploaded videos, club logos, and rosters stay strictly local (`outputs/workspace/`).
- **License:** Sportation is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see [LICENSE](LICENSE). Third-party dependencies (including `ultralytics` YOLO under AGPL-3.0) remain subject to their respective licenses.

---

## Contributing

Contributions are warmly welcome! All changes follow a **Fork → Branch → Pull Request** workflow, and every pull request requires automated CI checks and explicit approval from [@SararT97](https://github.com/SararT97) via `.github/CODEOWNERS`. Please read [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Contributors & Team

| Contributor | GitHub | Focus Area |
| :--- | :--- | :--- |
| **SararT97** | [@SararT97](https://github.com/SararT97) | Project Lead & Maintainer |
| **Mevlüt Kaya** | [@Kayamev](https://github.com/Kayamev) | Computer Vision |
| **Mehmet Gür** | [@mehmettgur](https://github.com/mehmettgur) | Computer Vision |
| **Tuana Canal** | [@tuanacanal](https://github.com/tuanacanal) | Computer Vision (Pitch / Keypoint Detection) |
| **Yusuf Emir Cömert** | [@yusufemircomert](https://github.com/yusufemircomert) | Machine Learning, Tactical Analytics & RAG |
