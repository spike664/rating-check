"""Attribute-versus-metric analysis, exactly as fixed in docs/PROTOCOL.md.

A cell is one hypothesis (attribute, metric) in one position group. For every cell the
analysis gives the Spearman correlation, its bootstrap interval, the noise ceiling of the
metric, the noise-corrected correlation, a one-sided permutation p-value, the Holm-adjusted
p-value over all testable cells, and one outcome label.
"""

import numpy as np
import pandas as pd

from ratingcheck import stats
from ratingcheck.season import GROUPS

HYPOTHESES = [
    ("H1", "attacking_finishing", "finishing"),
    ("H2", "attacking_short_passing", "short_passing"),
    ("H3", "skill_long_passing", "long_passing"),
    ("H4", "attacking_crossing", "crossing"),
    ("H5", "skill_dribbling", "gatt_win"),
    ("H6", "skill_ball_control", "gatt_win"),
    ("H7", "defending_standing_tackle", "gdef_win"),
    ("H8", "defending_sliding_tackle", "gdef_win"),
    ("H9", "attacking_heading_accuracy", "air_win"),
    ("H10", "power_jumping", "air_win"),
    ("H11", "mentality_aggression", "fouls_p90"),
]
CONTROLS = [
    ("N1", "skill_fk_accuracy", "gdef_win"),
    ("N2", "mentality_penalties", "air_win"),
    ("N3", "skill_curve", "fouls_p90"),
]
ATTRIBUTES = sorted({a for _, a, _ in HYPOTHESES + CONTROLS})
GROUP_ORDER = list(GROUPS.values())

MIN_PLAYERS = 100
CEILING_CUTOFF = 0.50
SUPPORTED_CORRECTED = 0.30
ALPHA = 0.05
SEED = 2018
N_BOOT = 2000
N_PERM = 10_000


def main_league_and_team(pm: pd.DataFrame) -> pd.DataFrame:
    """League and team in which each player played the most minutes."""
    out = {}
    for col in ("league", "teamId"):
        mins = pm.groupby(["playerId", col])["minutes"].sum().reset_index()
        mins = mins.sort_values(["playerId", "minutes", col], ascending=[True, False, True])
        out[col] = mins.drop_duplicates("playerId").set_index("playerId")[col]
    return pd.DataFrame(out).rename(columns={"teamId": "team"})


def player_table(
    season_metrics: pd.DataFrame,
    pm: pd.DataFrame,
    links: pd.DataFrame,
    ratings: pd.DataFrame,
) -> pd.DataFrame:
    """One row per eligible player: group, league, team, minutes, metrics and attributes.

    `season_metrics` is indexed by playerId and has a `group` column. `links` has playerId,
    player_id (SoFIFA, missing when unmatched) and status. `ratings` is one snapshot with
    player_id and the attribute columns. Unmatched players and players missing from the
    snapshot are dropped.
    """
    table = season_metrics.join(main_league_and_team(pm), how="left")
    links = links.dropna(subset=["player_id"]).astype({"player_id": int})
    table = table.join(links.set_index("playerId")[["player_id", "status"]], how="inner")
    rated = ratings.set_index("player_id")[ATTRIBUTES]
    table = table.join(rated, on="player_id", how="inner")
    return table


def ceilings_from(reliability: pd.DataFrame) -> dict[tuple[str, str], float]:
    """(group, metric) -> noise ceiling, from results/metric_reliability.csv."""
    return {(r.group, r.metric): float(r.ceiling) for r in reliability.itertuples()}


def _cell_sample(table: pd.DataFrame, group: str, attribute: str, metric: str):
    sub = table[table["group"] == group][[attribute, metric]].dropna()
    return sub[attribute].to_numpy(float), sub[metric].to_numpy(float)


def run_cells(
    table: pd.DataFrame,
    pairs: list[tuple[str, str, str]],
    ceilings: dict[tuple[str, str], float],
    alternative: str = "greater",
    test_all: bool = False,
    n_boot: int = N_BOOT,
    n_perm: int = N_PERM,
    test: bool = True,
) -> pd.DataFrame:
    """Correlation, interval, ceiling and (for testable cells) p-value of every cell.

    With test_all, every cell with at least 3 players gets a p-value (used for the controls).
    With test=False no p-values are computed (used for the sensitivity analyses).
    """
    rows = []
    for pair_id, attribute, metric in pairs:
        for group in GROUP_ORDER:
            x, y = _cell_sample(table, group, attribute, metric)
            n = len(x)
            ceiling = ceilings.get((group, metric), np.nan)
            row = {
                "id": pair_id,
                "attribute": attribute,
                "metric": metric,
                "group": group,
                "n": n,
                "ceiling": ceiling,
            }
            if n >= 3:
                rho = stats.spearman(x, y)
                low, high = stats.bootstrap_ci(x, y, n_boot=n_boot, seed=SEED)
            else:
                rho = low = high = np.nan
            row.update(rho=rho, ci_low=low, ci_high=high)
            row["rho_corrected"] = rho / ceiling if ceiling > 0 else np.nan
            if n < MIN_PLAYERS:
                row["status"] = "not enough data"
            elif not ceiling >= CEILING_CUTOFF:
                row["status"] = "noise-limited"
            else:
                row["status"] = "testable"
            tested = test and (row["status"] == "testable" or (test_all and n >= 3))
            row["p"] = (
                stats.permutation_p(x, y, n_perm=n_perm, seed=SEED, alternative=alternative)
                if tested
                else np.nan
            )
            rows.append(row)
    return pd.DataFrame(rows)


def label_cells(cells: pd.DataFrame) -> pd.DataFrame:
    """Holm correction over testable cells and the outcome label of every cell."""
    cells = cells.copy()
    testable = cells["status"] == "testable"
    cells["p_holm"] = np.nan
    cells.loc[testable, "p_holm"] = stats.holm(cells.loc[testable, "p"].to_numpy())
    labels = cells["status"].where(~testable)
    significant = testable & (cells["p_holm"] < ALPHA)
    strong = cells["rho_corrected"] >= SUPPORTED_CORRECTED
    labels[significant & strong] = "supported"
    labels[significant & ~strong] = "weak"
    labels[testable & ~significant] = "no evidence"
    cells["label"] = labels
    cells["opposite_sign"] = (cells["label"] == "no evidence") & (cells["ci_high"] < 0)
    cells.attrs["tests"] = int(testable.sum())
    return cells


def control_cells(table, ceilings, n_boot: int = N_BOOT, n_perm: int = N_PERM) -> pd.DataFrame:
    """Negative controls: two-sided test, not in the Holm family, clean if CI contains 0."""
    cells = run_cells(
        table,
        CONTROLS,
        ceilings,
        alternative="two-sided",
        test_all=True,
        n_boot=n_boot,
        n_perm=n_perm,
    )
    cells["clean"] = (cells["ci_low"] <= 0) & (cells["ci_high"] >= 0)
    return cells


def shuffle_attributes(table: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Shuffle the attribute values among the players of each group (one draw)."""
    rng = np.random.default_rng(seed)
    out = table.copy()
    for group in GROUP_ORDER:
        idx = np.flatnonzero((out["group"] == group).to_numpy())
        perm = rng.permutation(idx)
        values = out[ATTRIBUTES].to_numpy()
        values[idx] = values[perm]
        out[ATTRIBUTES] = values
    return out


def regression_cells(table: pd.DataFrame, n_boot: int = N_BOOT) -> pd.DataFrame:
    """Secondary model per cell: z(metric) ~ z(attribute) + league indicators + log minutes."""
    rows = []
    for pair_id, attribute, metric in HYPOTHESES:
        for group in GROUP_ORDER:
            sub = table[table["group"] == group][[attribute, metric, "league", "minutes"]]
            sub = sub.dropna()
            row = {"id": pair_id, "group": group, "n": len(sub)}
            if len(sub) >= MIN_PLAYERS:
                y = _z(sub[metric])
                leagues = pd.get_dummies(sub["league"], drop_first=True, dtype=float)
                X = np.column_stack(
                    [np.ones(len(sub)), _z(sub[attribute]), np.log(sub["minutes"]), leagues]
                )
                row["beta"] = stats.ols_coef(y, X, 1)
                row["beta_low"], row["beta_high"] = stats.bootstrap_coef_ci(
                    y, X, 1, n_boot=n_boot, seed=SEED
                )
            rows.append(row)
    return pd.DataFrame(rows)


def _z(s: pd.Series) -> np.ndarray:
    v = s.to_numpy(float)
    return (v - v.mean()) / v.std()


SENSITIVITY_COLUMNS = ["analysis", "id", "group", "n", "rho", "ci_low", "ci_high"]


def sensitivity_cells(table: pd.DataFrame, name: str, n_boot: int = N_BOOT) -> pd.DataFrame:
    """Correlation and interval of every hypothesis cell, with no test and no label."""
    cells = run_cells(table, HYPOTHESES, {}, n_boot=n_boot, test=False)
    return cells.assign(analysis=name)[SENSITIVITY_COLUMNS]


def team_centred(table: pd.DataFrame, attribute: str, metric: str, group: str) -> pd.DataFrame:
    """Attribute and metric minus their team means, within one group.

    Players who are the only one of their team in the cell are dropped: centring leaves
    them at exactly zero on both variables, which carries no information.
    """
    sub = table[table["group"] == group][[attribute, metric, "team"]].dropna()
    sub = sub[sub.groupby("team")[attribute].transform("size") > 1]
    means = sub.groupby("team")[[attribute, metric]].transform("mean")
    return sub[[attribute, metric]] - means


def team_centred_cells(table: pd.DataFrame, n_boot: int = N_BOOT) -> pd.DataFrame:
    rows = []
    for pair_id, attribute, metric in HYPOTHESES:
        for group in GROUP_ORDER:
            c = team_centred(table, attribute, metric, group)
            x, y = c[attribute].to_numpy(float), c[metric].to_numpy(float)
            row = {"analysis": "team_centred", "id": pair_id, "group": group, "n": len(c)}
            if len(c) >= 3:
                row["rho"] = stats.spearman(x, y)
                row["ci_low"], row["ci_high"] = stats.bootstrap_ci(x, y, n_boot=n_boot, seed=SEED)
            rows.append(row)
    return pd.DataFrame(rows)[SENSITIVITY_COLUMNS]


def is_outfield(positions: pd.Series) -> pd.Series:
    """True unless the first listed position is GK (Leone `player_positions`)."""
    return positions.fillna("").str.split(",").str[0].str.strip() != "GK"


def range_restriction(table: pd.DataFrame, snapshot: pd.DataFrame) -> pd.DataFrame:
    """Spread of every hypothesis attribute in each group against all outfield players."""
    everyone = snapshot[is_outfield(snapshot["player_positions"])]
    rows = []
    for attribute in sorted({a for _, a, _ in HYPOTHESES}):
        sd_all = everyone[attribute].std()
        for group in GROUP_ORDER:
            values = table.loc[table["group"] == group, attribute].dropna()
            rows.append(
                {
                    "attribute": attribute,
                    "group": group,
                    "n": len(values),
                    "mean": values.mean(),
                    "sd": values.std(),
                    "sd_all_outfield": sd_all,
                    "sd_ratio": values.std() / sd_all,
                }
            )
    return pd.DataFrame(rows)
