# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

SafeScoreNG: a Python CLI that aggregates reputation data for a URL/domain/IP from multiple threat-intelligence providers (Google Safe Browsing, URLhaus, APIVoid, MXToolbox, Sender Score) and produces a normalized composite score (0-100, higher = safer). Includes experimental PyTorch/scikit-learn ML analysis. The scoring framework is formally specified in `SafeScoreNG_Spec.md` (score scale, categories SAFE/LOW_RISK/MODERATE_RISK/HIGH_RISK, report JSON structure, weighting and critical-veto rules) — consult it before changing scoring logic.

## Commands

```bash
# Setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run a scan (Typer CLI)
python main.py example.com --pretty            # formatted JSON
python main.py example.com --no-cache          # bypass SQLite cache
python main.py example.com --ml-analyze        # add experimental ML analysis

# Train the PyTorch risk model (writes models/safescore_net.pth)
python scripts/train.py

# Generate synthetic training data
python scripts/generate_data.py
```

API keys go in `.env` at the repo root: `GOOGLE_SAFE_BROWSING_API_KEY`, `APIVOID_API_KEY`, `MXTOOLBOX_API_KEY`, `SENDERSCORE_API_KEY`.

There is no test suite.

## Architecture

- `main.py` — Typer entry point. Sets `KMP_DUPLICATE_LIB_OK=TRUE` / `OMP_NUM_THREADS=1` **before** importing torch/sklearn to avoid a macOS OpenMP hang; keep that ordering.
- `safescore/engine.py` — `SafeScoreEngine` orchestrates: check cache, fan out to provider services, compute the weighted composite score, persist.
- `safescore/services/` — one module per provider (`google.py`, `urlhaus.py`, `apivoid.py`, `mxtoolbox.py`, `senderscore.py`), all built on `base.py`. To add a provider, implement the base service interface here and wire it into the engine.
- `safescore/models.py` — Pydantic report/signal models (the CLI supports both Pydantic v1 and v2 dump paths).
- `safescore/storage.py` — SQLite cache layer (`safescore.db`) to avoid redundant API calls.
- `safescore/ml.py` — `DeepRiskNet` (PyTorch) plus scikit-learn anomaly detection; trained weights live in `models/`, training data in `training_data.csv`.
- `scripts/vast_manager.sh` — helper for running training on Vast.ai GPU instances.
