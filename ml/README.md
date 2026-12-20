# `ml/` — Machine Learning & Tactical Analytics Module

> **Status:** Skeleton ready — modular ML analytics, visualization, and RAG migration is scheduled for Phase 2 (see [docs/ROADMAP.md](../docs/ROADMAP.md)).

## Planned Responsibilities

- **Tactical Event Detection**: Pass detection, shot & cross detection, and ball possession analysis from 2D tracking data.
- **Physical Metrics**: Per-player and per-team running distances and movement summaries.
- **Visualizations**: Heatmaps, passing networks, average player positions, and optional video overlays.
- **Kloppy Integration**: Interoperability with standard sports tracking/event analytics workflows.
- **Tactical Q&A (RAG)**: Optional Retrieval-Augmented Generation over structured match statistics using ChromaDB and environment-configured LLM providers (`GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env`).

## Tracking Data

Large match tracking CSVs are excluded from Git by default. See [data/README.md](data/README.md) for directory conventions.
