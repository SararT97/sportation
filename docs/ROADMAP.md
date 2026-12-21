# Sportation Roadmap

## Phase 1 — Repository Foundation ✅
- [x] Establish clean monorepo structure (`cv/`, `ml/`, `app/`, `docs/`)
- [x] Configure contributor governance (`CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `SECURITY.md`)
- [x] Set up CI hygiene & automated `pytest` workflow
- [x] Publish bilingual documentation (`README.md` + `README.tr.md`) under GNU AGPL-3.0

## Phase 2 — CV, ML & Match Analyzer Studio (`v0.1.0`) ✅
- [x] Modular `sportation-cv` package (`cv/`) with auto bbox/keypoint pitch detection, shared CLIP backbone, bounded 1..12 `StableIDAllocator`, model manager, CLI, and unit tests
- [x] Modular `sportation-ml` package (`ml/`) with running distances, possession, pass detection & zones, shot/cross detection, high-res vector pitch visualizations, offline/LLM Q&A, synthetic sample demo, CLI, and unit tests
- [x] Local Web & Desktop **Sportation Match Analyzer (`app/`)** with Video/CSV/Demo modes, live progress, Club Logo & Squad Personalization Studio, Tracker ID → Player mapping, video markers, and EN/TR UI
- [x] Effortless setup: Windows (`install.ps1` + `start_sportation.bat`), macOS/Linux (`install.sh` + `start.sh`), and CPU/GPU `Dockerfile` + `docker-compose.yml`
- [x] Publish trained `.pt` weights to GitHub Releases (`v0.1.0-models`)
- [x] Activate GitHub Branch Protection Rulesets and security scanning

## Future Enhancements
- [ ] Multi-match season dashboards and trend comparison across fixtures
- [ ] Exportable branded PDF match reports directly from the Match Analyzer UI
- [ ] Live camera / RTSP stream ingestion support
