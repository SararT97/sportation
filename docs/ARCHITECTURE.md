# Sportation Architecture

## High-Level Pipeline

Sportation is organized into loosely coupled domain modules that communicate through structured tracking and analytics files rather than fragile direct cross-imports.

```mermaid
flowchart TD
    subgraph Input["Input (User-Provided, Gitignored)"]
        VID["Match Video (.mp4)"]
        WTS["YOLO Weights (.pt)"]
    end

    subgraph CV["cv/ — Computer Vision"]
        DET["Detection\n(Players, Goalkeepers, Referees, Ball)"]
        PITCH["Pitch Keypoint Detection\n& Homography (ViewTransformer)"]
        TEAM["Team Classification\n(CLIP + HSV + UMAP + KMeans)"]
        TRACK["Per-Team ByteTrack &\nKalman Ball Tracker"]
        PHYS["Speed, Direction & 2D\nCoordinate Extraction"]
        DET --> TEAM --> TRACK --> PHYS
        PITCH --> PHYS
    end

    subgraph Contract["Data Contract"]
        CSV["Structured Tracking CSV\n(frame, object_id, team_id, x_2d, y_2d, speed, ...)"]
    end

    subgraph ML["ml/ — Machine Learning & Analytics"]
        EVENTS["Event Detection\n(Passes, Shots, Crosses, Possession)"]
        MET["Physical Metrics\n(Running Distances, Speed Zones)"]
        VIS["Visualizations\n(Heatmaps, Pass Networks, Avg Positions)"]
        RAG["Tactical Q&A (RAG)\n(ChromaDB + Gemini / OpenAI)"]
    end

    subgraph RL["rl/ — Reinforcement Learning (Future Phase)"]
        SIM["Tactical Simulation & Policy Learning"]
    end

    VID --> DET
    VID --> PITCH
    WTS --> DET
    WTS --> PITCH
    PHYS --> CSV
    CSV --> EVENTS
    CSV --> MET
    EVENTS --> VIS
    MET --> VIS
    EVENTS --> RAG
    MET --> RAG
    CSV -.->|"Phase 3"| SIM
```

## Module Boundaries

1. **`cv/` (Computer Vision)**
   - Responsible for converting raw video frames into annotated preview videos and structured per-frame 2D pitch tracking data.
   - Must never hardcode user-specific absolute paths; model and video paths are configured via CLI arguments or environment variables (`.env`).
2. **`ml/` (Machine Learning & Analytics)**
   - Consumes structured tracking CSVs (and optional match summary CSVs for RAG).
   - Computes tactical events, physical load metrics, pitch visualizations, and LLM-powered Q&A.
3. **`rl/` (Reinforcement Learning — Planned)**
   - Intentionally deferred until `cv/` and `ml/` are cleanly refactored and stabilized.
   - Will consume the same standardized tracking CSV contract so upstream pipelines do not need breaking changes.
