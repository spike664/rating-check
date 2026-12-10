"""Season metrics for eligible players, their spread, and split-half noise ceilings.

Needs data/processed/player_match.csv from build_player_match.py.
Writes:
  data/processed/player_season.csv   metrics of every eligible player (not committed)
  results/metric_reliability.csv     reliability and noise ceiling, overall and per group
  results/metric_distribution.csv    spread of every metric per position group
"""

from pathlib import Path

import pandas as pd

from ratingcheck import season, wyscout

RAW = Path("data/raw/wyscout")


def main() -> None:
    pm = pd.read_csv("data/processed/player_match.csv")
    roles = wyscout.load_players(RAW).set_index("playerId")["role"]
    dates = pd.concat([wyscout.load_matches(RAW, a) for a in wyscout.LEAGUES])
    dates = dates.set_index("matchId")["dateutc"]

    eligible = season.eligible_players(pm, roles)
    metrics = season.season_metrics(pm).reindex(eligible.index)
    metrics.insert(0, "group", eligible)
    metrics.to_csv("data/processed/player_season.csv")

    odd, even = season.split_halves(pm, dates)
    parts = [season.reliability(odd, even, eligible.index).assign(group="all")]
    for group in season.GROUPS.values():
        players = eligible[eligible == group].index
        parts.append(season.reliability(odd, even, players).assign(group=group))
    rel = pd.concat(parts, ignore_index=True)[
        ["group", "metric", "players", "half_r", "reliability", "ceiling"]
    ]
    rel.to_csv("results/metric_reliability.csv", index=False, float_format="%.4f")

    dist = metrics.groupby("group")[season.METRICS].describe().stack(level=0, future_stack=True)
    dist.to_csv("results/metric_distribution.csv", float_format="%.4f")

    print(f"Eligible outfield players (>= {season.MIN_MINUTES} min): {len(eligible)}")
    print(eligible.value_counts().to_string())
    print()
    print(rel.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
