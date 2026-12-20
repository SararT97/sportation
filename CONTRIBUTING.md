# Contributing to Sportation

Thank you for your interest in contributing to **Sportation**! We welcome bug reports, documentation improvements, feature proposals, and code contributions from the community.

## Governance & Approval Policy

To keep the codebase clean, secure, and cohesive:
- The `main` branch is protected. **Direct pushes to `main` are not allowed.**
- All contributions—whether from core collaborators or external developers—must go through a **Pull Request (PR)**.
- Every PR requires passing automated CI checks and explicit **review and approval from the repository maintainer ([@SararT97](https://github.com/SararT97))** via `.github/CODEOWNERS`.

---

## How to Contribute (Fork & PR Workflow)

1. **Fork** the repository to your own GitHub account.
2. **Clone** your fork locally:
   ```bash
   git clone https://github.com/<your-username>/Sportation.git
   cd Sportation
   git remote add upstream https://github.com/SararT97/Sportation.git
   ```
3. **Create a focused feature branch** from `main`:
   ```bash
   git checkout -b feat/cv-improved-tracker
   # or: fix/ml-pass-detection-edge-case
   # or: docs/update-quickstart
   ```
4. **Make your changes** cleanly and test them locally.
5. **Verify hygiene rules** before committing:
   - No hardcoded absolute local paths (`C:\Users\...`, `/Users/...`, `/home/...`). Use relative paths via `pathlib.Path`, CLI arguments, or environment variables.
   - No API keys, tokens, credentials, or `.env` files.
   - No large binary artifacts (`.pt`, `.pth`, `.onnx`, `.mp4`, `.zip`, etc.) or copyrighted broadcast videos/datasets.
   - Keep commits clear and atomic.
6. **Push** to your fork and **open a Pull Request** targeting `SararT97/Sportation:main`, filling out the PR template completely.
7. **Respond to review feedback.** Once CI passes and `@SararT97` approves, your PR will be merged (typically via Squash & Merge).

---

## Branch Naming Convention

- `feat/<module>-<short-description>` — New features (e.g., `feat/cv-homography-smoothing`)
- `fix/<module>-<short-description>` — Bug fixes (e.g., `fix/ml-heatmap-bounds`)
- `refactor/<module>-<short-description>` — Code structure improvements
- `docs/<short-description>` — Documentation updates

---

## Coding Standards

- Target **Python 3.10+**.
- Prefer clear, modular functions and `pathlib.Path` for cross-platform (Windows/Linux/macOS) compatibility.
- Keep `cv/` and `ml/` loosely coupled through well-defined CSV/JSON schemas rather than cross-importing internal scripts.
- Update `README.md` (and `README.tr.md` if possible) whenever user-facing setup or CLI usage changes.

---

## Licensing of Contributions

By submitting a Pull Request to Sportation, you agree that your contributions will be licensed under the project's **GNU AGPL-3.0** license (see [LICENSE](LICENSE)).
