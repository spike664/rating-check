"""Leave-one-league-out replication and the exploratory league offset (PROTOCOL 9.1, 11).

Leave one league out: the xG and xP models are refitted without one league and used to score
every shot and pass of that league. Doing this for all five leagues gives every shot and pass
a value from a model that never saw its league. Season metrics are rebuilt from those values
and each cell's correlation is computed separately among the players whose main league is the
held-out league.
"""

import numpy as np
import pandas as pd

from ratingcheck import analysis, metrics

REFERENCE_LEAGUE = "England"
MIN_LEAGUES_POSITIVE = 4


def leave_one_league_out(
    df: pd.DataFrame, features: list[str], target: str, new_model, league_col: str = "area"
) -> pd.Series:
    """Prediction for every row from a model fitted on the other leagues only."""
    pred = pd.Series(np.nan, index=df.index)
    for league in sorted(df[league_col].unique()):
        held_out = df[league_col] == league
        model = new_model().fit(df.loc[~held_out, features], df.loc[~held_out, target])
        pred[held_out] = model.predict_proba(df.loc[held_out, features])[:, 1]
    return pred


def replace_expected(pm: pd.DataFrame, shots: pd.DataFrame, passes: pd.DataFrame) -> pd.DataFrame:
    """Player-match table with np_xg and the *_xp columns rebuilt from new shot/pass values.

    `shots` needs an `xg` column and `passes` an `xp` column. Counts of shots, goals, passes
    and completions do not change.
    """
    new = metrics.shot_counts(shots)[[*metrics.KEY, "np_xg"]].merge(
        metrics.pass_counts(passes).filter(regex=r"^(playerId|matchId|.*_xp)$"),
        on=metrics.KEY,
        how="outer",
    )
    replaced = [c for c in new.columns if c not in metrics.KEY]
    out = pm.drop(columns=replaced).merge(new, on=metrics.KEY, how="left")
    out[replaced] = out[replaced].fillna(0)
    return out[pm.columns]


def per_league_cells(table: pd.DataFrame, n_boot: int = analysis.N_BOOT) -> pd.DataFrame:
    """rho and interval of every hypothesis cell within each league (main league of player)."""
    parts = []
    for league in sorted(table["league"].dropna().unique()):
        sub = table[table["league"] == league]
        cells = analysis.run_cells(sub, analysis.HYPOTHESES, {}, n_boot=n_boot, test=False)
        parts.append(
            cells.assign(league=league)[["league", "id", "group", "n", "rho", "ci_low", "ci_high"]]
        )
    return pd.concat(parts, ignore_index=True)


def replication_summary(league_cells: pd.DataFrame, primary: pd.DataFrame) -> pd.DataFrame:
    """Leagues with positive rho per cell, and 'replicated' for supported or weak cells."""
    positive = (
        league_cells.assign(pos=league_cells["rho"] > 0)
        .groupby(["id", "group"], sort=False)["pos"]
        .sum()
        .rename("leagues_positive")
    )
    out = primary.set_index(["id", "group"])[["label"]].join(positive).reset_index()
    eligible = out["label"].isin(["supported", "weak"])
    out["replicated"] = pd.Series(pd.NA, index=out.index, dtype=object)
    out.loc[eligible, "replicated"] = out.loc[eligible, "leagues_positive"] >= MIN_LEAGUES_POSITIVE
    return out


def _bootstrap_coefs(y, X, cols, n_boot, seed):
    rng = np.random.default_rng(seed)
    n = len(y)
    draws = np.empty((n_boot, len(cols)))
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        beta, *_ = np.linalg.lstsq(X[idx], y[idx], rcond=None)
        draws[b] = beta[cols]
    return np.percentile(draws, [2.5, 97.5], axis=0)


def league_offset(
    table: pd.DataFrame, primary: pd.DataFrame, n_boot: int = analysis.N_BOOT
) -> pd.DataFrame:
    """For supported and weak cells: attribute points ~ z(metric) + league indicators.

    League coefficients are rating points relative to the reference league for players with
    the same metric value. Exploratory only: leagues differ in real quality.
    """
    keep = primary[primary["label"].isin(["supported", "weak"])]
    pairs = {pid: (attr, met) for pid, attr, met in analysis.HYPOTHESES}
    rows = []
    for cell in keep.itertuples():
        attribute, metric = pairs[cell.id]
        sub = table[table["group"] == cell.group][[attribute, metric, "league"]].dropna()
        leagues = sorted(set(sub["league"]) - {REFERENCE_LEAGUE})
        dummies = np.column_stack([(sub["league"] == lg).to_numpy(float) for lg in leagues])
        m = sub[metric].to_numpy(float)
        X = np.column_stack([np.ones(len(sub)), (m - m.mean()) / m.std(), dummies])
        y = sub[attribute].to_numpy(float)
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        cols = list(range(2, 2 + len(leagues)))
        low, high = _bootstrap_coefs(y, X, cols, n_boot, analysis.SEED)
        for k, league in enumerate(leagues):
            rows.append(
                {
                    "id": cell.id,
                    "group": cell.group,
                    "label": cell.label,
                    "league": league,
                    "n": len(sub),
                    "offset": beta[2 + k],
                    "ci_low": low[k],
                    "ci_high": high[k],
                }
            )
    return pd.DataFrame(rows)
