# Sportation

<p align="center">
  <strong>Modular Computer Vision & Machine Learning Football Analytics Platform</strong>
</p>

<p align="center">
  🇬🇧 <strong>English</strong> | 🇹🇷 <a href="README.tr.md">Türkçe</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue.svg" alt="License: AGPL-3.0"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg" alt="PRs Welcome"></a>
  <a href="docs/ROADMAP.md"><img src="https://img.shields.io/badge/Status-Active%20Refactoring-orange.svg" alt="Status"></a>
</p>

---

## Overview

**Sportation** is an open-source football (soccer) video and tracking analytics platform built over 1–2 years of research and engineering. It transforms broadcast football footage into structured 2D pitch coordinates, physical performance metrics, tactical visualizations, and natural-language tactical Q&A.

The repository is structured as a modular monorepo:
- **`cv/` — Computer Vision Pipeline**: Player, goalkeeper, referee, ball, and pitch keypoint detection; homography projection to a 2D pitch plane; team classification (CLIP + HSV + UMAP/KMeans); per-team multi-object tracking (ByteTrack); Kalman-filtered ball tracking; and real-world speed/distance extraction.
- **`ml/` — Machine Learning & Tactical Analytics**: Pass detection, shot & cross detection, possession calculation, running distance analysis, heatmaps, passing networks, average positions, Kloppy integration, and optional RAG-based tactical Q&A.
- **`rl/` — Reinforcement Learning *(Planned — Phase 3)***: Tactical simulation and decision-making modules will be integrated in a future release once CV and ML stabilization is complete.

> **Current Development Status:** The repository foundation is now live while the `cv/` and `ml/` modules undergo modular refactoring and cleanup ahead of our first public `v0.1.0` release. See [docs/ROADMAP.md](docs/ROADMAP.md).

---

## System Architecture

```mermaid
flowchart LR
    V["Match Video\n(User-Provided)"] --> CV["cv/\nDetection, Homography,\nTeam ID & Tracking"]
    CV -->|"Structured Tracking CSV\n(2D Pitch Coordinates)"| ML["ml/\nPass/Shot/Possession,\nHeatmaps & RAG Q&A"]
    CV -.->|"Planned (Future Phase)"| RL["rl/\nReinforcement Learning"]
    ML -.->|"Planned (Future Phase)"| RL
```

For full module boundaries and data contracts, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Repository Structure

```text
Sportation/
├── .github/                # CODEOWNERS, PR/Issue templates, CI workflow
├── cv/                     # Computer Vision module (detection, homography, tracking)
│   └── models/             # Local model weights directory (gitignored; see cv/models/README.md)
├── ml/                     # Machine Learning, analytics, visualizations & RAG
│   └── data/               # Local tracking CSV directory (gitignored; see ml/data/README.md)
├── docs/                   # Architecture & project roadmap
├── .env.example            # Environment variable template (never commit .env)
├── CONTRIBUTING.md         # Contributor guide & PR review process
├── CODE_OF_CONDUCT.md      # Community guidelines
├── SECURITY.md             # Vulnerability reporting policy
├── LICENSE                 # GNU AGPL-3.0 License
├── README.md               # English documentation (default)
└── README.tr.md            # Turkish documentation
```

---

## Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/SararT97/Sportation.git
   cd Sportation
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` with your local model paths and optional LLM API keys (`GEMINI_API_KEY` / `OPENAI_API_KEY`). **Never commit `.env`.**

3. **Explore module setup guides**
   - Computer Vision pipeline: [cv/README.md](cv/README.md)
   - Machine Learning & Analytics: [ml/README.md](ml/README.md)

---

## Data, Media & Third-Party License Notice

- **No Copyrighted Broadcast Footage or Datasets Included:** This repository does **not** distribute match videos, extracted video frames, or third-party broadcast datasets. Users must supply their own properly licensed match footage and tracking data.
- **Model Weights:** Trained weights (`.pt`, `.onnx`, etc.) are excluded from Git version control. See [cv/models/README.md](cv/models/README.md) for expected model interfaces.
- **License:** Sportation is licensed under the **GNU Affero General Public License v3.0 (AGPL-3.0)** — see [LICENSE](LICENSE). Third-party dependencies (including `ultralytics` YOLO under AGPL-3.0 and other Python packages) remain subject to their respective licenses.

---

## Contributing

External contributions are warmly welcome! All changes follow a **Fork → Branch → Pull Request** workflow, and every pull request is reviewed and approved by the project maintainer ([@SararT97](https://github.com/SararT97)) before merging into `main`.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.

---

## Contributors & Team

Sportation is the result of collaborative work by:

| Contributor | GitHub | Focus Area |
| :--- | :--- | :--- |
| **SararT97** | [@SararT97](https://github.com/SararT97) | Project Lead & Maintainer |
| **Mevlüt Kaya** | [@Kayamev](https://github.com/Kayamev) | Computer Vision |
| **Mehmet Gür** | [@mehmettgur](https://github.com/mehmettgur) | Computer Vision & RL |
| **Tuana Canal** | [@tuanacanal](https://github.com/tuanacanal) | Computer Vision (Pitch / Keypoint Detection) |
| **Yusuf Emir Cömert** | [@yusufemircomert](https://github.com/yusufemircomert) | Machine Learning, Tactical Analytics & RAG |

*Thank you to everyone who has contributed to building and improving Sportation.*
