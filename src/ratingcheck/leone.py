"""Load FIFA player ratings from Leone's SoFIFA-based Kaggle dataset."""

from pathlib import Path

import pandas as pd

# Snapshots fixed in advance (see docs/PROTOCOL.md once written).
# Primary: last FIFA 18 update before 31 May 2018. Secondary: the September 2017 launch.
PRIMARY_FIFA18 = "2018-05-30"
LAUNCH_FIFA18 = "2017-09-18"

# The FIFA 23 release of the dataset names the date column fifa_update_date;
# the FC 24 release names it update_as_of. Both are mapped to update_date.
DATE_COLUMNS = ["fifa_update_date", "update_as_of"]

ID_COLUMNS = [
    "player_id",
    "fifa_version",
    "fifa_update",
    "short_name",
    "long_name",
    "dob",
    "player_positions",
    "club_name",
    "league_name",
]

ATTRIBUTE_COLUMNS = [
    "overall",
    "attacking_crossing",
    "attacking_finishing",
    "attacking_heading_accuracy",
    "attacking_short_passing",
    "skill_dribbling",
    "skill_long_passing",
    "skill_ball_control",
    "power_jumping",
    "mentality_aggression",
    "defending_standing_tackle",
    "defending_sliding_tackle",
    "skill_fk_accuracy",
    "mentality_penalties",
    "skill_curve",
]


def load_ratings(csv_path: Path, versions: list[int], chunksize: int = 500_000) -> pd.DataFrame:
    """Rows for the given FIFA versions, with identity and attribute columns only.

    The file is read in chunks so the multi-gigabyte all-updates release fits in memory.
    """
    header = set(pd.read_csv(csv_path, nrows=0).columns)
    date_cols = [c for c in DATE_COLUMNS if c in header]
    if not date_cols:
        raise ValueError(f"{csv_path} has no update date column ({DATE_COLUMNS})")
    missing = set(ID_COLUMNS + ATTRIBUTE_COLUMNS) - header
    if missing:
        raise ValueError(f"{csv_path} is missing columns {sorted(missing)}")
    usecols = ID_COLUMNS + ATTRIBUTE_COLUMNS + [date_cols[0]]
    parts = [
        chunk[chunk["fifa_version"].isin(versions)]
        for chunk in pd.read_csv(csv_path, usecols=usecols, chunksize=chunksize)
    ]
    df = pd.concat(parts, ignore_index=True).rename(columns={date_cols[0]: "update_date"})
    df["fifa_version"] = df["fifa_version"].astype(int)
    df["update_date"] = pd.to_datetime(df["update_date"])
    df["dob"] = pd.to_datetime(df["dob"])
    return df


def snapshot(df: pd.DataFrame, version: int, on_or_before: str | None = None) -> pd.DataFrame:
    """All players in the single latest update of `version` on or before the given date.

    Only players present in that update are returned. A player who dropped out of the
    database in an earlier update is not carried forward with an old rating.
    """
    rows = df[df["fifa_version"] == version]
    if on_or_before is not None:
        rows = rows[rows["update_date"] <= pd.Timestamp(on_or_before)]
    if rows.empty:
        raise ValueError(f"no FIFA {version} update on or before {on_or_before}")
    latest = rows["update_date"].max()
    snap = rows[rows["update_date"] == latest]
    if snap["player_id"].duplicated().any():
        raise ValueError(f"duplicate player_id in FIFA {version} update of {latest.date()}")
    return snap.reset_index(drop=True)


def list_updates(df: pd.DataFrame) -> pd.DataFrame:
    """Number of players per (version, update date). Used to check which snapshots exist."""
    return df.groupby(["fifa_version", "update_date"]).size().rename("players").reset_index()
