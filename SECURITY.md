# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability, exposed credential, or safety issue in **Sportation**, **please do NOT open a public GitHub Issue**.

Instead, report it privately using one of the following methods:
1. **GitHub Private Vulnerability Reporting** via the repository's **Security → Advisories → Report a vulnerability** page (once enabled on GitHub).
2. Contact the maintainer ([@SararT97](https://github.com/SararT97)) directly with:
   - A clear description of the issue and affected module (`cv/`, `ml/`, `.github/`, etc.)
   - Steps to reproduce or proof of concept
   - Any suggested remediation

We will acknowledge your report and work on a fix promptly.

## Security Hygiene for Contributors

- Never commit `.env` files, LLM API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`), Hugging Face tokens, or cloud credentials.
- Always load secrets via environment variables (see `.env.example`).
- Our CI workflow automatically screens pull requests for common secret patterns and oversized binary files.
