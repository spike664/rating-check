"""Rebuild every processed table and result from the raw data with one command.

    python scripts/run_all.py

Needs data/raw/wyscout and data/raw/leone_fifa23/male_players.csv (see DATA_SOURCES.md).
Runs each step in order and stops at the first failure. Every random step is seeded, so a
rerun on the same machine gives identical files; the MD5 of every results file is printed at
the end to check this.
"""

import hashlib
import subprocess
import sys
import time
from pathlib import Path

STEPS = [
    "run_matching.py",
    "match_bias.py",
    "build_xg.py",
    "build_pass_model.py",
    "build_player_match.py",
    "build_metrics.py",
    "build_ratings.py",
    "run_analysis.py",
    "run_sensitivity.py",
    "run_replication.py",
    "make_results_table.py",
    "make_figures.py",
]
HERE = Path(__file__).parent


def main() -> None:
    Path("results").mkdir(exist_ok=True)
    for step in STEPS:
        print(f"\n=== {step} ===", flush=True)
        start = time.time()
        subprocess.run([sys.executable, str(HERE / step)], check=True)
        print(f"--- {step} done in {time.time() - start:.0f} s", flush=True)

    print("\nMD5 of every results file")
    for path in sorted(Path("results").glob("*.csv")):
        digest = hashlib.md5(path.read_bytes()).hexdigest()
        print(f"{digest}  {path.as_posix()}")


if __name__ == "__main__":
    main()
