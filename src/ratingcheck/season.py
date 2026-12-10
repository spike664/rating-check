"""Season-level metrics per player, eligibility, and split-half reliability.

Metrics (higher is better, except fouls which is a plain rate):
  finishing      (non-penalty goals - xG) per shot
  short_passing  (completed - xP) per short pass
  long_passing   (completed - xP) per long pass
  crossing       (completed - xP) per cross
  gatt_win       ground attacking duel win rate   (won / (won + lost))
  gdef_win       ground defending duel win rate
  air_win        air duel win rate
  fouls_p90      aggression fouls per 90 minutes

A metric is left missing for a player with fewer opportunities than MIN_OPPORTUNITIES
(shots, passes of that kind, or duels of that kind) in the matches used.

Split-half reliability: each player's matches are put in date order and split into odd and
even matches; the metric is computed on each half, the two halves are correlated across
players (Spearman), and the Spearman-Brown formula gives the reliability of the full season.
The noise ceiling is the square root of that reliability: the largest correlation the metric
could show with a perfectly measured quantity.
"""

import numpy as np
import pandas as pd

METRICS = [
    "finishing",
    "short_passing",
    "long_passing",
    "crossing",
    "gatt_win",
    "gdef_win",
    "air_win",
    "fouls_p90",
]
MIN_OPPORTUNITIES = {
    "finishing": 10,
    "short_passing": 100,
    "long_passing": 30,
    "crossing": 20,
    "gatt_win": 20,
    "gdef_win": 20,
    "air_win": 20,
    "fouls_p90": 0,
}
MIN_MINUTES = 900
GROUPS = {"DF": "defender", "MD": "midfielder", "FW": "forward"}


def _totals(pm: pd.DataFrame) -> pd.DataFrame:
    return (
        pm.drop(columns=["matchId", "teamId", "league"], errors="ignore").groupby("playerId").sum()
    )


def _rates_and_opportunities(s: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Raw metric values and the number of opportunities behind each, from summed counts."""
    rates, opp = pd.DataFrame(index=s.index), pd.DataFrame(index=s.index)
    with np.errstate(divide="ignore", invalid="ignore"):
        rates["finishing"] = (s["np_goals"] - s["np_xg"]) / s["shots"]
        opp["finishing"] = s["shots"]
        for cat, name in [
            ("short", "short_passing"),
            ("long", "long_passing"),
            ("cross", "crossing"),
        ]:
            rates[name] = (s[f"{cat}_completed"] - s[f"{cat}_xp"]) / s[f"{cat}_passes"]
            opp[name] = s[f"{cat}_passes"]
        for kind in ("gatt", "gdef", "air"):
            n = s[f"{kind}_won"] + s[f"{kind}_lost"]
            rates[f"{kind}_win"] = s[f"{kind}_won"] / n
            opp[f"{kind}_win"] = n
        rates["fouls_p90"] = s["fouls"] / s["minutes"] * 90
        opp["fouls_p90"] = s["minutes"]
    return rates, opp


def season_metrics(pm: pd.DataFrame, scale: float = 1.0) -> pd.DataFrame:
    """One row per player from player-match rows (any subset of matches).

    A metric is missing where opportunities fall below `scale` x MIN_OPPORTUNITIES (at least 1);
    `scale` = 0.5 is used for the half-seasons in the reliability check.
    """
    s = _totals(pm)
    rates, opp = _rates_and_opportunities(s)
    out = pd.DataFrame({"minutes": s["minutes"]})
    for m in METRICS:
        enough = opp[m] >= max(MIN_OPPORTUNITIES[m] * scale, 1)
        out[m] = rates[m].where(enough)
        out[f"{m}_n"] = opp[m]
    return out


def eligible_players(
    pm: pd.DataFrame, roles: pd.Series, min_minutes: int = MIN_MINUTES
) -> pd.Series:
    """Position group for every outfield player with at least `min_minutes` league minutes."""
    minutes = pm.groupby("playerId")["minutes"].sum()
    group = roles.map(GROUPS)
    return group.reindex(minutes[minutes >= min_minutes].index).dropna()


def split_halves(pm: pd.DataFrame, match_dates: pd.Series) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Odd and even matches of each player, in date order."""
    pm = pm.assign(date=pm["matchId"].map(match_dates))
    pm = pm.sort_values(["playerId", "date", "matchId"])
    order = pm.groupby("playerId").cumcount()
    return pm[order % 2 == 0].drop(columns="date"), pm[order % 2 == 1].drop(columns="date")


def spearman_brown(r: float) -> float:
    return 2 * r / (1 + r)


def reliability(odd: pd.DataFrame, even: pd.DataFrame, players: pd.Index) -> pd.DataFrame:
    """Split-half reliability and noise ceiling of every metric over `players`."""
    a = season_metrics(odd, scale=0.5).reindex(players)
    b = season_metrics(even, scale=0.5).reindex(players)
    rows = []
    for m in METRICS:
        both = a[m].notna() & b[m].notna()
        n = int(both.sum())
        r = a.loc[both, m].rank().corr(b.loc[both, m].rank()) if n >= 3 else np.nan
        rel = spearman_brown(r) if pd.notna(r) else np.nan
        ceiling = np.sqrt(max(rel, 0.0)) if pd.notna(rel) else np.nan
        rows.append(
            {"metric": m, "players": n, "half_r": r, "reliability": rel, "ceiling": ceiling}
        )
    return pd.DataFrame(rows)
