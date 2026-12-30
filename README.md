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
   URLHAUS_API_KEY=your_key
   APIVOID_API_KEY=your_key
   MXTOOLBOX_API_KEY=your_key
   SENDERSCORE_API_KEY=your_key
   ```

   Set only the keys you have. Remove unused lines. URLhaus uses an [abuse.ch Auth-Key](https://urlhaus.abuse.ch/api/). The APIVoid adapter uses [URL Reputation v2](https://docs.apivoid.com/url-reputation-api/), and MXToolbox uses the [blacklist lookup API](https://mxtoolbox.com/api/api-reference-7). The Sender Score endpoint is experimental and unverified.

## Usage

Run the tool using the CLI:

```bash
python main.py example.com --pretty --ml-analyze
```

URL providers receive an HTTPS URL for bare domains and IPs. Supply a full URL to check a specific scheme and path. Host lookups receive the hostname only.

The CLI writes one JSON report to stdout. Only active providers count toward the score. If none return usable data, the composite score and category are null, ML is skipped, and the command exits with status 1. Check each provider's status and error message. Use `--no-cache` after changing keys to refresh any previously scored result.

### Options
- `TARGET`: The URL, Domain, or IP to scan.
- `--pretty`: Output formatted JSON.
- `--no-cache`: Force a fresh scan (ignore cache).
- `--ml-analyze`: Run experimental ML analysis on the results.

## Tests

Run `python -m unittest discover -s tests -v` with the virtual environment active. The tests use simulated provider responses, a temporary database and the bundled model.

## Troubleshooting
- **OpenSSL Warning**: On macOS, you might see a warning about LibreSSL. This is usually harmless for this tool as long as requests succeed.
- **Hangs**: If the tool hangs during import, the built-in workaround for OpenMP conflicts (`KMP_DUPLICATE_LIB_OK=TRUE`) should handle it.
