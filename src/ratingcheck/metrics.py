"""Per player-match counts for every real-world metric.

Everything is counted per (playerId, matchId) so that season totals, rates and split-half
reliability (odd vs even matches) can all be built from the same table.

Definitions (fixed here, restated in docs/PROTOCOL.md):
- Duels: won / lost from Wyscout's outcome tags; "neutral" duels are not counted.
  Ground attacking, ground defending and air duels are kept separate.
- Fouls: committed fouls of the types Foul, Late card foul, Out of game foul and Violent foul.
  Hand fouls, protests, simulation and time-wasting are not counted.
- Finishing: non-penalty shots (open play and direct free kicks), goals and summed xG.
- Passing: completed passes and summed xP, split into
    short  - simple, high, smart passes and launches shorter than 30 m
    long   - the same types, 30 m or longer
    cross  - crosses (any length, including those with a placeholder end location)
  Head passes and hand passes are not used for these metrics.
"""

import pandas as pd

from ratingcheck import events as ev

AGGRESSION_FOULS = {ev.FOUL_PLAIN, ev.LATE_CARD_FOUL, ev.OUT_OF_GAME_FOUL, ev.VIOLENT_FOUL}
LONG_PASS_METRES = 30.0
OPEN_PASS_TYPES = {ev.SIMPLE_PASS, ev.HIGH_PASS, ev.SMART_PASS, ev.LAUNCH}
DUEL_TYPES = {
    ev.GROUND_ATTACKING_DUEL: "gatt",
    ev.GROUND_DEFENDING_DUEL: "gdef",
    ev.AIR_DUEL: "air",
}
KEY = ["playerId", "matchId"]


def duel_counts(events: pd.DataFrame) -> pd.DataFrame:
    d = events[(events["eventId"] == ev.DUEL) & events["subEventId"].isin(DUEL_TYPES)].copy()
    d["kind"] = d["subEventId"].map(DUEL_TYPES)
    d["won"] = d["tag_ids"].map(lambda t: ev.WON in t).astype(int)
    d["lost"] = d["tag_ids"].map(lambda t: ev.LOST in t).astype(int)
    out = d.pivot_table(index=KEY, columns="kind", values=["won", "lost"], aggfunc="sum")
    out.columns = [f"{kind}_{res}" for res, kind in out.columns]
    return out.reset_index()


def foul_counts(events: pd.DataFrame) -> pd.DataFrame:
    f = events[(events["eventId"] == ev.FOUL) & events["subEventId"].isin(AGGRESSION_FOULS)]
    return f.groupby(KEY).size().rename("fouls").reset_index()


def shot_counts(shots: pd.DataFrame) -> pd.DataFrame:
    """`shots` is the output of xg.shots_table with an `xg` column."""
    return (
        shots.groupby(KEY)
        .agg(shots=("goal", "size"), np_goals=("goal", "sum"), np_xg=("xg", "sum"))
        .reset_index()
    )


def pass_category(passes: pd.DataFrame) -> pd.Series:
    """'short', 'long', 'cross' or None for each pass."""
    open_type = passes["subEventId"].isin(OPEN_PASS_TYPES)
    cat = pd.Series(None, index=passes.index, dtype=object)
    cat[open_type & (passes["length"] < LONG_PASS_METRES)] = "short"
    cat[open_type & (passes["length"] >= LONG_PASS_METRES)] = "long"
    cat[passes["subEventId"] == ev.CROSS] = "cross"
    return cat


def pass_counts(passes: pd.DataFrame) -> pd.DataFrame:
    """`passes` is the output of passes.passes_table with an `xp` column."""
    p = passes.assign(cat=pass_category(passes)).dropna(subset=["cat"])
    agg = p.groupby([*KEY, "cat"]).agg(
        passes=("completed", "size"), completed=("completed", "sum"), xp=("xp", "sum")
    )
    out = agg.unstack("cat")
    out.columns = [f"{cat}_{val}" for val, cat in out.columns]
    return out.reset_index()


def player_match_table(
    minutes: pd.DataFrame, events: pd.DataFrame, shots: pd.DataFrame, passes: pd.DataFrame
) -> pd.DataFrame:
    """One row per player-match with minutes > 0 and every count (missing counts are 0)."""
    table = minutes[minutes["minutes"] > 0][[*KEY, "teamId", "minutes"]]
    events = events[events["playerId"] != 0]  # stoppages and other events with no player
    for part in (duel_counts(events), foul_counts(events), shot_counts(shots), pass_counts(passes)):
        table = table.merge(part, on=KEY, how="left")
    counts = [c for c in table.columns if c not in (*KEY, "teamId", "minutes")]
    table[counts] = table[counts].fillna(0)
    return table
