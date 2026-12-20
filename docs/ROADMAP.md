# Sportation Roadmap

## Phase 1 — Repository Foundation (Current)
- [x] Establish clean monorepo structure (`cv/`, `ml/`, `docs/`) ready for future `rl/` integration
- [x] Configure contributor governance (`CODEOWNERS`, PR/Issue templates, `CONTRIBUTING.md`, `SECURITY.md`)
- [x] Set up CI hygiene checks (Python syntax, Ruff lint, secret & oversized file guards)
- [x] Publish bilingual documentation (`README.md` + `README.tr.md`) under GNU AGPL-3.0

## Phase 2 — CV & ML Refactoring and Public Release (`v0.1.0`)
- [ ] Refactor and migrate `cv/` modular pipeline with clean CLI entrypoints, relative paths, and environment-based config
- [ ] Refactor and migrate `ml/` analytics, visualization, Kloppy, and RAG modules (removing all hardcoded paths and loading API keys strictly from `.env`)
- [ ] Standardize the CV → ML tracking CSV schema and document sample format
- [ ] Add unit/smoke tests for core CV and ML utilities
- [ ] Run full pre-publish security & size audit
- [ ] Flip repository from Private to **Public** and enable GitHub Branch Protection Rulesets on `main`
- [ ] Tag and publish `v0.1.0`

## Phase 3 — Reinforcement Learning Integration (`v0.2.0` — Planned)
- [ ] Clean, modularize, and document the `rl/` module
- [ ] Integrate `rl/` with the standardized `cv/` + `ml/` tracking schema
- [ ] Add reproducible training/evaluation configs and documentation
