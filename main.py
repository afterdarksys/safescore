import os
# Workaround for OpenMP runtime conflict (common on macOS with torch/sklearn)
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

import typer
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
    
    options = {"indent": 2 if pretty else None}
    if report.ml_analysis is None:
        options["exclude"] = {"ml_analysis"}
    dump = getattr(report, "model_dump_json", report.json)
    typer.echo(dump(**options))
    if report.composite_score is None:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
