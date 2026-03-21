# SafeScoreNG

SafeScoreNG is a tool for aggregating reputation data from multiple sources (Google Safe Browsing, URLhaus, APIVoid, MXToolbox, Sender Score) to assess the safety of a URL or domain.

## Features
- **Multi-Source Aggregation**: Queries multiple threat intelligence providers.
- **Composite Scoring**: Calculates a normalized SafeScoreNG (0-100) based on weighted signals and critical vetos.
- **Caching**: Local SQLite cache (`safescore.db`) to prevent redundant API calls.
- **Machine Learning**: Integrated PyTorch and Scikit-Learn modules for anomaly detection and risk scoring (experimental).

## Installation

1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Configure API Keys:
   Create a `.env` file in the root directory:
   ```env
   GOOGLE_SAFE_BROWSING_API_KEY=your_key
   APIVOID_API_KEY=your_key
   MXTOOLBOX_API_KEY=your_key
   SENDERSCORE_API_KEY=your_key
   ```

## Usage

Run the tool using the CLI:

```bash
python main.py example.com --pretty --ml-analyze
```

### Options
- `TARGET`: The URL, Domain, or IP to scan.
- `--pretty`: Output formatted JSON.
- `--no-cache`: Force a fresh scan (ignore cache).
- `--ml-analyze`: Run experimental ML analysis on the results.

## Troubleshooting
- **OpenSSL Warning**: On macOS, you might see a warning about LibreSSL. This is usually harmless for this tool as long as requests succeed.
- **Hangs**: If the tool hangs during import, the built-in workaround for OpenMP conflicts (`KMP_DUPLICATE_LIB_OK=TRUE`) should handle it.
