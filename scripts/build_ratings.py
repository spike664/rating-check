"""FIFA 18 ratings of the two protocol snapshots, for the analysis.

Reads the Leone all-updates release once (this takes a few minutes) and writes
data/processed/ratings_fifa18.csv (not committed) with one row per player per snapshot:
  primary  latest update on or before 30 May 2018
  launch   latest update on or before 18 September 2017
"""

import sys
from pathlib import Path

import pandas as pd

from ratingcheck import leone

DEFAULT = Path("data/raw/leone_fifa23/male_players.csv")
OUT = Path("data/processed/ratings_fifa18.csv")


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    ratings = leone.load_ratings(path, [18])
    parts = []
    for name, date in [("primary", leone.PRIMARY_FIFA18), ("launch", leone.LAUNCH_FIFA18)]:
        snap = leone.snapshot(ratings, 18, date).assign(snapshot=name)
        print(
            f"{name}: update {int(snap['fifa_update'].iloc[0])}, "
            f"{snap['update_date'].iloc[0].date()}, {len(snap)} players"
        )
        parts.append(snap)
    cols = ["snapshot", "player_id", "fifa_update", "update_date", "player_positions"]
    out = pd.concat(parts, ignore_index=True)[cols + leone.ATTRIBUTE_COLUMNS]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    print(f"Wrote {OUT} ({len(out)} rows)")


if __name__ == "__main__":
    main()
