"""Load the Wyscout public event dataset (Pappalardo et al., 2019)."""

import json
from pathlib import Path

import pandas as pd

LEAGUES = ["England", "France", "Germany", "Italy", "Spain"]
EXTRAS = ["European_Championship", "World_Cup"]

EVENT_FIELDS = {
    "id",
    "matchId",
    "teamId",
    "playerId",
    "eventId",
    "eventName",
    "subEventId",
    "subEventName",
    "matchPeriod",
    "eventSec",
    "positions",
    "tags",
}
MATCH_FIELDS = {"wyId", "competitionId", "seasonId", "dateutc", "duration", "teamsData"}
PLAYER_FIELDS = {"wyId", "shortName", "firstName", "lastName", "birthDate", "role"}


def _read_json(path: Path) -> list:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def check_fields(records: list, required: set, label: str) -> None:
    """Raise ValueError if any record is missing a required field."""
    for i, rec in enumerate(records):
        missing = required - rec.keys()
        if missing:
            raise ValueError(f"{label} record {i} is missing {sorted(missing)}")


def load_events(raw_dir: Path, area: str) -> pd.DataFrame:
    """One row per event. Start and end coordinates are split into columns."""
    records = _read_json(Path(raw_dir) / "events" / f"events_{area}.json")
    check_fields(records, EVENT_FIELDS, f"events_{area}")
    df = pd.DataFrame.from_records(records)
    start = df["positions"].map(lambda p: p[0] if len(p) > 0 else {})
    end = df["positions"].map(lambda p: p[1] if len(p) > 1 else {})
    df["x_start"] = start.map(lambda p: p.get("x"))
    df["y_start"] = start.map(lambda p: p.get("y"))
    df["x_end"] = end.map(lambda p: p.get("x"))
    df["y_end"] = end.map(lambda p: p.get("y"))
    df["tag_ids"] = df["tags"].map(lambda tags: [t["id"] for t in tags])
    df["area"] = area
    return df.drop(columns=["positions", "tags"])


def load_matches(raw_dir: Path, area: str) -> pd.DataFrame:
    """One row per match."""
    records = _read_json(Path(raw_dir) / "matches" / f"matches_{area}.json")
    check_fields(records, MATCH_FIELDS, f"matches_{area}")
    rows = [
        {
            "matchId": m["wyId"],
            "competitionId": m["competitionId"],
            "seasonId": m["seasonId"],
            "dateutc": m["dateutc"],
            "duration": m["duration"],
            "area": area,
        }
        for m in records
    ]
    return pd.DataFrame(rows)


def load_lineups(raw_dir: Path, area: str) -> pd.DataFrame:
    """One row per player listed for a match: starter or bench, with substitutions.

    minute_in / minute_out are left empty here; minutes played are computed later.
    """
    records = _read_json(Path(raw_dir) / "matches" / f"matches_{area}.json")
    rows = []
    for m in records:
        for team_id, team in m["teamsData"].items():
            formation = team.get("formation") or {}
            subs = formation.get("substitutions") or []
            if subs == "null":
                subs = []
            sub_in = {s["playerIn"]: s["minute"] for s in subs}
            sub_out = {s["playerOut"]: s["minute"] for s in subs}
            for status in ("lineup", "bench"):
                for p in formation.get(status) or []:
                    pid = p["playerId"]
                    red = str(p.get("redCards", "0"))
                    rows.append(
                        {
                            "matchId": m["wyId"],
                            "teamId": int(team_id),
                            "playerId": pid,
                            "starter": status == "lineup",
                            "sub_in_minute": sub_in.get(pid),
                            "sub_out_minute": sub_out.get(pid),
                            "red_card_minute": int(red) if red.isdigit() and red != "0" else None,
                        }
                    )
    return pd.DataFrame(rows)


def load_players(raw_dir: Path) -> pd.DataFrame:
    """One row per player in players.json."""
    records = _read_json(Path(raw_dir) / "players.json")
    check_fields(records, PLAYER_FIELDS, "players")
    rows = [
        {
            "playerId": p["wyId"],
            "shortName": p["shortName"],
            "firstName": p["firstName"],
            "lastName": p["lastName"],
            "birthDate": p["birthDate"],
            "role": p["role"]["code2"],
        }
        for p in records
    ]
    return pd.DataFrame(rows)


def minutes_played(lineups: pd.DataFrame, match_length: int = 90) -> pd.Series:
    """Minutes per (matchId, playerId) row from lineups, substitutions and red cards.

    A player is on from kick-off (starter) or their entry minute (substitute) until they are
    substituted, sent off, or the match ends. Stoppage time is not counted: minutes are capped
    at `match_length`, so a red card in added time counts as playing the full match.
    """
    start = lineups["sub_in_minute"].where(~lineups["starter"], 0)
    end = (
        pd.concat([lineups["sub_out_minute"], lineups["red_card_minute"]], axis=1)
        .astype(float)
        .min(axis=1)
        .fillna(match_length)
        .clip(upper=match_length)
    )
    played = lineups["starter"] | lineups["sub_in_minute"].notna()
    return (end - start).clip(lower=0).where(played, 0)
