"""Data loading, decile summaries, verdicts and percentile helpers for the Streamlit explorer."""

from pathlib import Path

import numpy as np
import pandas as pd

from ratingcheck import analysis, figures, season

PLAIN_ATTR = {
    "attacking_finishing": "Finishing",
    "attacking_short_passing": "Short passing",
    "skill_long_passing": "Long passing",
    "attacking_crossing": "Crossing",
    "skill_dribbling": "Dribbling",
    "skill_ball_control": "Ball control",
    "defending_standing_tackle": "Standing tackle",
    "defending_sliding_tackle": "Sliding tackle",
    "attacking_heading_accuracy": "Heading",
    "power_jumping": "Jumping",
    "mentality_aggression": "Aggression",
}

GROUP_PLURAL = {
    "defender": "Defenders",
    "midfielder": "Midfielders",
    "forward": "Forwards",
}

METRIC_PHRASES = {
    "finishing": {
        "more": "score more than their chances are worth",
        "less": "score less than their chances are worth",
        "no": "finish no better",
        "chance": "shots",
        "what": "non-penalty goals minus expected goals, per shot (min 10 shots)",
        "unit": "pct_pts",
    },
    "short_passing": {
        "more": "complete more short passes than expected",
        "less": "complete fewer short passes than expected",
        "no": "are no better at completing short passes",
        "chance": "passes",
        "what": "completed short passes (< 30 m) minus expected completion (min 100 passes)",
        "unit": "pct_pts",
    },
    "long_passing": {
        "more": "complete more long passes than expected",
        "less": "complete fewer long passes than expected",
        "no": "are no better at completing long passes",
        "chance": "long passes",
        "what": "completed long passes (>= 30 m) minus expected completion (min 30 passes)",
        "unit": "pct_pts",
    },
    "crossing": {
        "more": "complete more crosses than expected",
        "less": "complete fewer crosses than expected",
        "no": "are no better at completing crosses",
        "chance": "crosses",
        "what": "completed crosses minus expected completion (min 20 crosses)",
        "unit": "pct_pts",
    },
    "gatt_win": {
        "more": "win more of their attacking take-ons",
        "less": "win fewer of their attacking take-ons",
        "no": "win no more of their attacking take-ons",
        "chance": "take-ons",
        "what": "share of ground attacking duels won (min 20 duels)",
        "unit": "pct",
    },
    "gdef_win": {
        "more": "win more of their tackles",
        "less": "win fewer of their tackles",
        "no": "win no more of their tackles",
        "chance": "tackles",
        "what": "share of ground defending duels won (min 20 duels)",
        "unit": "pct",
    },
    "air_win": {
        "more": "win more headers",
        "less": "win fewer headers",
        "no": "win no more headers",
        "chance": "headers",
        "what": "share of aerial duels won (min 20 duels)",
        "unit": "pct",
    },
    "fouls_p90": {
        "more": "commit more fouls",
        "less": "commit fewer fouls",
        "no": "commit no more fouls",
        "chance": "matches",
        "what": "fouls committed per 90 minutes",
        "unit": "rate",
    },
}

VERDICT_MAP = {
    "supported": ("Clear yes", "#11804f", "#ffffff"),
    "weak": ("Slightly", "#b9e3c9", "#13201a"),
    "no evidence": ("No link", "#e6ebe8", "#13201a"),
    "opposite sign": ("The opposite", "#9b1b3c", "#ffffff"),
    "noise-limited": ("Too random to tell", "#f0f3f1", "#13201a"),
}

QUIZ_ITEMS = [
    ("H9", "defender"),
    ("H4", "defender"),
    ("H5", "forward"),
    ("H5", "defender"),
    ("H11", "defender"),
]


def load_explorer_data(
    processed_dir: Path = Path("data/processed"),
    results_dir: Path = Path("results"),
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load the primary eligible player table (with display labels) and primary cell results."""
    season_df = pd.read_csv(processed_dir / "player_season.csv", index_col="playerId")
    pm = pd.read_csv(processed_dir / "player_match.csv")
    matches = pd.read_csv(processed_dir / "matches.csv")
    ratings = pd.read_csv(processed_dir / "ratings_fifa18.csv")
    primary_ratings = ratings[ratings["snapshot"] == "primary"]

    table = analysis.player_table(
        season_df, pm, matches[["playerId", "player_id", "status"]], primary_ratings
    )
    meta_cols = ["playerId", "shortName", "short_name", "long_name", "birthDate", "role"]
    meta = matches[meta_cols].drop_duplicates("playerId").set_index("playerId")
    opp_cols = [f"{m}_n" for m in season.METRICS if f"{m}_n" in season_df.columns]
    table = table.join(meta, how="left")
    if opp_cols:
        missing_opp = [c for c in opp_cols if c not in table.columns]
        if missing_opp:
            table = table.join(season_df[missing_opp], how="left")

    extra = primary_ratings.set_index("player_id")[["overall", "player_positions"]]
    table = table.join(extra, on="player_id", how="left")
    table["display_name"] = table["short_name"].fillna(table["shortName"]).astype(str)

    cells = pd.read_csv(results_dir / "primary_cells.csv")
    return table, cells


def load_summary_bundle(results_dir: Path = Path("results")) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load combined 33-cell results table and per-league LOLO correlations."""
    summary = pd.read_csv(results_dir / "results_table.csv")
    lolo = pd.read_csv(results_dir / "lolo_cells.csv")
    return summary, lolo


def cell_verdict_key(row: pd.Series) -> str:
    if bool(row.get("opposite_sign", False)):
        return "opposite sign"
    return str(row["label"])


def plain_sentence(row: pd.Series) -> str:
    """Plain-language summary sentence for one hypothesis cell."""
    attr = PLAIN_ATTR.get(str(row["attribute"]), str(row["attribute"]))
    grp = GROUP_PLURAL[str(row["group"])].lower()
    m = METRIC_PHRASES[str(row["metric"])]
    key = cell_verdict_key(row)
    if key == "supported":
        return f"Yes. Among {grp}, those with a higher {attr} rating clearly {m['more']}."
    if key == "weak":
        return f"Slightly. {grp.capitalize()} with a higher {attr} rating {m['more']}, but only by a little."
    if key == "opposite sign":
        return f"The opposite. {grp.capitalize()} with a higher {attr} rating actually {m['less']}."
    if key == "no evidence":
        return f"No. {grp.capitalize()} with a higher {attr} rating {m['no']} than lower-rated ones."
    return (
        f"Can't tell. One season gives too few {m['chance']} to rank {grp} fairly on this, "
        "so it wasn't tested."
    )


def _check_status(value: float, primary: float) -> str:
    if pd.isna(value) or pd.isna(primary):
        return "n/a"
    same_sign = (value > 0 and primary > 0) or (value < 0 and primary < 0)
    if same_sign and abs(value) >= 0.5 * abs(primary):
        return "Holds"
    if same_sign:
        return "Weaker"
    return "Gone"


def robustness_checks(row: pd.Series, league_rhos: pd.Series) -> list[dict[str, str]]:
    """Return the five plain-language robustness checks for a tested cell."""
    primary = float(row["rho"])
    opp = bool(row.get("opposite_sign", False))
    same_dir = int((league_rhos < 0).sum() if opp else (league_rhos > 0).sum())
    league_val = primary if same_dir >= 4 else -primary
    return [
        {
            "name": "Every league on its own",
            "detail": f"{same_dir} of {len(league_rhos)} leagues point the same way",
            "status": _check_status(league_val, primary),
        },
        {
            "name": "Ratings from the start of the season",
            "detail": f"September ratings: {row['launch_rho']:+.2f}",
            "status": _check_status(float(row["launch_rho"]), primary),
        },
        {
            "name": "Compared with team-mates only",
            "detail": f"Within the same team: {row['team_centred_rho']:+.2f}",
            "status": _check_status(float(row["team_centred_rho"]), primary),
        },
        {
            "name": "Stricter playing-time cut",
            "detail": f"1,500+ minutes: {row['min_1500_rho']:+.2f}",
            "status": _check_status(float(row["min_1500_rho"]), primary),
        },
        {
            "name": "Looser playing-time cut",
            "detail": f"600+ minutes: {row['min_600_rho']:+.2f}",
            "status": _check_status(float(row["min_600_rho"]), primary),
        },
    ]


def decile_bins(
    table: pd.DataFrame, attribute: str, metric: str, group: str, n_bins: int = 10
) -> pd.DataFrame:
    """Split players in one position group into equal-count rating bins with median and IQR."""
    sub = table[table["group"] == group][[attribute, metric]].dropna().copy()
    if len(sub) < n_bins:
        return pd.DataFrame(columns=["x_mean", "y_med", "y_q25", "y_q75", "count"])
    # Rank first so tied integer FIFA ratings split into balanced groups deterministically.
    sub["bin"] = pd.qcut(sub[attribute].rank(method="first"), q=n_bins, labels=False)
    grouped = sub.groupby("bin", observed=True)
    return pd.DataFrame(
        {
            "x_mean": grouped[attribute].mean(),
            "y_med": grouped[metric].median(),
            "y_q25": grouped[metric].quantile(0.25),
            "y_q75": grouped[metric].quantile(0.75),
            "count": grouped[metric].size(),
        }
    ).reset_index(drop=True)


def group_percentiles(table: pd.DataFrame) -> pd.DataFrame:
    """Within-group percentiles (0-100) for all hypothesis attributes and real-world metrics."""
    cols = sorted({a for _, a, _ in analysis.HYPOTHESES} | {m for _, _, m in analysis.HYPOTHESES})
    pct = pd.DataFrame(index=table.index)
    for col in cols:
        if col in table.columns:
            pct[col] = table.groupby("group")[col].rank(pct=True) * 100.0
    return pct


def player_profile(
    table: pd.DataFrame,
    cells: pd.DataFrame,
    player_id: int,
    percentiles: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """One row per hypothesis (H1-H11) comparing attribute vs real metric percentile."""
    if player_id not in table.index:
        raise KeyError(f"playerId {player_id} not in table")
    if percentiles is None:
        percentiles = group_percentiles(table)

    player = table.loc[player_id]
    pct_row = percentiles.loc[player_id]
    group = str(player["group"])
    group_cells = cells[cells["group"] == group].set_index("id")

    rows = []
    for pair_id, attribute, metric in analysis.HYPOTHESES:
        cell = group_cells.loc[pair_id]
        opp_col = f"{metric}_n"
        opp = player[opp_col] if opp_col in table.columns else np.nan
        val = player[metric]
        m_pct = pct_row[metric] if pd.notna(val) and metric in pct_row.index else np.nan
        rows.append(
            {
                "id": pair_id,
                "attribute": attribute,
                "attribute_label": figures.ATTRIBUTE_LABELS.get(attribute, attribute),
                "rating": float(player[attribute]),
                "attr_pct": float(pct_row[attribute]),
                "metric": metric,
                "metric_label": figures.METRIC_LABELS.get(metric, metric),
                "metric_value": float(val) if pd.notna(val) else np.nan,
                "metric_pct": float(m_pct) if pd.notna(m_pct) else np.nan,
                "opportunities": int(opp) if pd.notna(opp) else 0,
                "min_opportunities": season.MIN_OPPORTUNITIES[metric],
                "group_rho": float(cell["rho"]),
                "ceiling": float(cell["ceiling"]) if pd.notna(cell["ceiling"]) else np.nan,
                "cell_label": (
                    "opposite sign"
                    if bool(cell.get("opposite_sign", False))
                    else str(cell["label"])
                ),
            }
        )
    return pd.DataFrame(rows)
