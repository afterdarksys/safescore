import os
# Workaround for OpenMP runtime conflict (common on macOS with torch/sklearn)
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

import typer
import json
from dotenv import load_dotenv
from safescore.engine import SafeScoreEngine

load_dotenv()

app = typer.Typer()

@app.command()
def scan(target: str, pretty: bool = False, no_cache: bool = False, ml_analyze: bool = False):
    """
    Scan a target (URL, IP, Domain) using SafeScoreNG.
    """
    engine = SafeScoreEngine()
    report = engine.scan(target, use_cache=not no_cache, run_ml=ml_analyze)
    
    # model_dump_json is available in Pydantic v2
    # If using v1, use .json()
    try:
        report_data = report.model_dump(mode='json')
    except AttributeError:
        # Fallback for Pydantic v1
        report_data = report.dict()

    if ml_analyze:
        # Manually run ML if requested to show output, as the engine just returns the report
        # Ideally the engine would return a richer object, but for now we do this:
        ml_results = engine.ml_manager.analyze(report)
        report_data["ml_analysis"] = ml_results

    if pretty:
        print(json.dumps(report_data, indent=2))
    else:
        print(json.dumps(report_data))

if __name__ == "__main__":
    app()
