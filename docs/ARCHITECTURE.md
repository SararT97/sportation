# Sportation Architecture

## High-Level Pipeline

Sportation is organized into three modular layers (`cv/`, `ml/`, and `app/`) that communicate through clean 2D match-analytics contracts.

```mermaid
flowchart TD
    subgraph Input["Input (100% Local on Club Hardware)"]
        VID["Match Video (.mp4)"]
        WTS["YOLO Weights (.pt)"]
    end

    subgraph CV["cv/ — Computer Vision (sportation-cv)"]
        DET["Detection\n(Players, Goalkeepers, Referees, Ball)"]
        PITCH["Pitch Keypoint / BBox Detection\n& Homography (ViewTransformer)"]
        TEAM["Team Classification\n(CLIP + HSV + UMAP + KMeans + TeamTracker)"]
        TRACK["ByteTrack + Stable 1..12 IDs &\nKalman Ball Tracker"]
        DET --> TEAM --> TRACK
        PITCH --> TRACK
    end

    subgraph ML["ml/ — Machine Learning & Tactical Analytics (sportation-ml)"]
        EVENTS["Event Detection\n(Passes, Pass Zones, Shots, Crosses, Possession)"]
        MET["Physical Metrics\n(Running Distances, Avg/Max Speeds)"]
        VIS["High-Resolution Pitch Visualizations\n(Heatmaps, Pass Networks, Avg Positions, Transitions)"]
        RAG["Tactical Q&A Assistant\n(Offline Metrics Engine + Optional Gemini / OpenAI)"]
    end

    subgraph APP["app/ — Match Analyzer Studio (sportation-app)"]
        UI["Local Web & Desktop UI\n(Video/CSV Upload, Club Logo & Squad Roster,\nTracker->Player Mapping, Video Markers)"]
    end

    VID --> DET
    VID --> PITCH
    WTS --> DET
    WTS --> PITCH
    TRACK -->|"2D Pitch Coordinates"| EVENTS
    TRACK -->|"2D Pitch Coordinates"| MET
    EVENTS --> VIS
    MET --> VIS
    EVENTS --> RAG
    MET --> RAG
    VIS --> UI
    RAG --> UI
```

## Module Boundaries

1. **`cv/` (`sportation-cv`)**: Converts raw match video into annotated footage (with optional 2D tactical radar) and 2D pitch coordinates (`frame, team_id, tracker_id, position_x, position_y, speed`).
2. **`ml/` (`sportation-ml`)**: Consumes 2D pitch coordinates to compute running distances, ball possession, passes, pitch-third zones, shots/crosses, high-resolution visualizations, and tactical Q&A (`match_summary.json`).
3. **`app/` (`sportation-app`)**: Local FastAPI server and zero-build dark-mode Web/Desktop UI giving clubs video/CSV upload, live progress, club branding & logo upload, squad roster management, Tracker ID → Player mapping, and video markers.
