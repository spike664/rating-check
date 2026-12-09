"""Compare matched and unmatched Wyscout players, to see whether dropping the unmatched
biases the sample. Reads data/processed/matches.csv written by run_matching.py."""

from pathlib import Path

import pandas as pd

from ratingcheck import wyscout

RAW = Path("data/raw/wyscout")


def league_minutes() -> pd.DataFrame:
    """Total league minutes per player and league."""
    frames = []
    for area in wyscout.LEAGUES:
        lineups = wyscout.load_lineups(RAW, area)
        lineups["minutes"] = wyscout.minutes_played(lineups)
        frames.append(
            lineups.groupby("playerId")["minutes"].sum().reset_index().assign(league=area)
        )
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    matches = pd.read_csv("data/processed/matches.csv")
    mins = league_minutes()
    per_player = mins.groupby("playerId")["minutes"].sum().rename("minutes").reset_index()
    df = matches.merge(per_player, on="playerId")
    df["linked"] = df["player_id"].notna()
    df["age_2018"] = 2018 - pd.to_datetime(df["birthDate"]).dt.year
    df["over_900"] = df["minutes"] >= 900

    summary = df.groupby("linked").agg(
        players=("playerId", "size"),
        median_minutes=("minutes", "median"),
        share_900_plus=("over_900", "mean"),
        median_age=("age_2018", "median"),
    )
    print("Matched (True) vs unmatched (False):")
    print(summary.round(3).to_string())
    print()
    print("Role mix (share within each group):")
    print(pd.crosstab(df["role"], df["linked"], normalize="columns").round(3).to_string())
    print()
    eligible = df[df["over_900"] & (df["role"] != "GK")]
    print(
        f"Outfield players with 900+ league minutes: {len(eligible)}, "
        f"of which matched: {eligible['linked'].sum()} ({eligible['linked'].mean():.1%})"
    )
    print("Unmatched among them:")
    print(
        eligible.loc[~eligible["linked"], ["shortName", "role", "minutes"]].to_string(index=False)
    )


if __name__ == "__main__":
    main()
