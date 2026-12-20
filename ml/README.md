# `ml/` — Sportation Machine Learning & Tactical Analytics Module

Consumes standardized 2D pitch tracking CSVs produced by the `cv/` module (or synthetic/external tracking CSVs) to compute physical performance metrics, tactical events, high-resolution visualizations, and natural-language tactical Q&A.

## Features

- **Physical Performance (`metrics.py`)**: Per-player and per-team running distances (meters), average/max speeds (km/h), and deterministic ball possession percentages.
- **Tactical Event Detection (`events.py`)**: Vectorized ball possession tracking, pass detection & accuracy, pass distribution by pitch thirds (defensive / middle / attacking), and shot & cross detection.
- **Trajectory Stabilization (`tracking.py`)**: Optional post-hoc ID stabilization (`RealTimeCSVProcessor` / `IDTracker`) and rolling-window coordinate smoothing.
- **High-Resolution Vector Pitch Visualizations (`visualizations.py`)**:
  - Team spatial heatmaps & top-4 featured player 2×2 heatmaps
  - Team pass maps & weighted passing networks
  - Combined average formation positions
  - Per-player running distance bars & team share charts
  - Pass zone distribution, pass accuracy, ball gain/loss differential, and defensive transition snapshots
- **Tactical Q&A & Optional RAG (`rag.py`)**: Instant offline match Q&A over `match_summary.json`, optional Gemini / OpenAI LLM answers via `.env`, and ChromaDB multi-week season indexing.
- **Zero-Dependency Quickstart Demo (`sample_data.py`)**: Built-in synthetic match generator so teams and developers can test the entire analytics pipeline without a GPU or copyrighted footage.

---

## Installation

```bash
# Core analytics & visualizations:
pip install -e ./ml

# With optional RAG & LLM providers (ChromaDB + SentenceTransformers + Gemini/OpenAI):
pip install -e "./ml[rag]"
```

---

## Usage

### Run Quickstart Synthetic Demo (No GPU Required)

```bash
sportation-ml demo --output-dir outputs/ml_demo --frames 600
```

### Analyze a Real CV Tracking CSV

```bash
sportation-ml analyze \
  --csv outputs/match_01/tracking_data.csv \
  --output-dir outputs/match_01/analytics \
  --team0 "Home FC" \
  --team1 "Away FC"
```

### Ask a Tactical Question About an Analyzed Match

```bash
sportation-ml ask \
  --summary outputs/match_01/analytics/match_summary.json \
  --question "Which players covered the most running distance?"
```

### Python API

```python
from sportation_ml import MLPipelineOptions, analyze_match_csv

result = analyze_match_csv(
    csv_path="outputs/match_01/tracking_data.csv",
    output_dir="outputs/match_01/analytics",
    options=MLPipelineOptions(team_0_name="Home FC", team_1_name="Away FC"),
)
print(result.summary_json, len(result.charts))
```
