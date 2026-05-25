# zad_2 — Python Upskill Exercise

Short description
A small Python exercise repository with scripts and functions used for learning and practicing Python development patterns.

Requirements
- Python 3.8+
- (optional) virtualenv / venv

Install & setup
1. Create and activate a virtual environment:
   - Windows: python -m venv .venv && .\.venv\Scripts\activate
2. Install uv (if not already installed) and use it to install dependencies from this repo's config.toml / uv.lock:
   - pip install uv
   - uv install
   - (If you need to re-lock or sync: uv sync)
3. There is no requirements.txt in this project — dependencies are managed via config.toml and uv.lock.

Run
- Run module or script (adjust path/name to actual module):
  - python -m src.main

Project layout
- README.md — this file
- config.toml — dependency configuration for uv
- uv.lock — locked dependency versions for uv
- src/ — project source code

Contributing
- Create a branch, add tests for new behavior, open a PR.

License
- MIT.
