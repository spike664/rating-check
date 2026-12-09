"""Link Wyscout players from the five club leagues to the FIFA 18 primary snapshot.

Writes, to data/processed/ (not committed):
  matches.csv       one row per Wyscout player who played, with match status and SoFIFA id
  match_review.csv  every case that needs a manual look (non-exact or weak matches)
Prints the match rate overall and per league.
"""

from pathlib import Path

import pandas as pd

from ratingcheck import leone, matching, wyscout

RAW = Path("data/raw")
OUT = Path("data/processed")


def league_players() -> pd.DataFrame:
    """Wyscout players who started or came on in at least one league match, with their league."""
    frames = []
    for area in wyscout.LEAGUES:
        lineups = wyscout.load_lineups(RAW / "wyscout", area)
        played = lineups[lineups["starter"] | lineups["sub_in_minute"].notna()]
        frames.append(played[["playerId"]].drop_duplicates().assign(league=area))
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    played = league_players()
    players = wyscout.load_players(RAW / "wyscout")
    players = players[players["playerId"].isin(played["playerId"])]
    missing = set(played["playerId"]) - set(players["playerId"])

    ratings = leone.load_ratings(RAW / "leone_fifa23" / "male_players.csv", [18])
    snap = leone.snapshot(ratings, 18, leone.PRIMARY_FIFA18)

    result = matching.match_players(players, snap)
    result = result.merge(players, on="playerId").merge(
        snap[["player_id", "short_name", "long_name", "dob"]], on="player_id", how="left"
    )
    for col in ["shortName", "firstName", "lastName"]:
        result[col] = result[col].map(matching.fix_escapes)
    result.to_csv(OUT / "matches.csv", index=False)

    review = result[(result["status"] != "matched") | (result["score"] == 1)]
    review.to_csv(OUT / "match_review.csv", index=False)

    linked = result["player_id"].notna()
    print(f"Players who played in the five leagues: {len(played['playerId'].unique())}")
    print(f"Missing from players.json: {len(missing)}")
    print(
        f"Snapshot: update {int(snap['fifa_update'].iloc[0])}, {snap['update_date'].iloc[0].date()}"
    )
    print(result["status"].value_counts().to_string())
    print(f"Linked: {linked.sum()} of {len(result)} ({linked.mean():.1%})")
    print(f"SoFIFA ids used twice: {result.loc[linked, 'player_id'].duplicated().sum()}")
    print(f"Rows to review: {len(review)} (non-exact, or only one shared name part)")
    per_league = played.merge(result[["playerId", "player_id"]], on="playerId", how="left")
    rate = per_league.groupby("league")["player_id"].agg(
        players="size", linked=lambda s: s.notna().sum()
    )
    rate["rate"] = (rate["linked"] / rate["players"]).round(3)
    print(rate.to_string())


if __name__ == "__main__":
    main()
