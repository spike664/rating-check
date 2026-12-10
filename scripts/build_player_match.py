"""Build the player-match table for the five leagues.

Needs data/processed/shots.csv and passes.csv from build_xg.py and build_pass_model.py.
Writes data/processed/player_match.csv (not committed).
"""

from pathlib import Path

import pandas as pd

from ratingcheck import metrics, wyscout

RAW = Path("data/raw/wyscout")


def main() -> None:
    shots = pd.read_csv("data/processed/shots.csv")
    passes = pd.read_csv("data/processed/passes.csv")
    tables = []
    for area in wyscout.LEAGUES:
        events = wyscout.load_events(RAW, area)
        lineups = wyscout.load_lineups(RAW, area)
        lineups["minutes"] = wyscout.minutes_played(lineups)
        table = metrics.player_match_table(
            lineups, events, shots[shots["area"] == area], passes[passes["area"] == area]
        )
        tables.append(table.assign(league=area))
    table = pd.concat(tables, ignore_index=True)
    table.to_csv("data/processed/player_match.csv", index=False)

    print(f"Player-match rows: {len(table)}  players: {table['playerId'].nunique()}")
    totals = (
        table.drop(columns=["playerId", "matchId", "teamId", "league"])
        .groupby(table["league"])
        .sum()
    )
    print(totals.round(1).T.to_string())


if __name__ == "__main__":
    main()
