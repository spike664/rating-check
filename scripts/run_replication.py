"""Leave-one-league-out replication and league offset (docs/PROTOCOL.md 9.1 and 11).

Needs data/processed/shots.csv, passes.csv, player_match.csv, matches.csv,
ratings_fifa18.csv, data/raw/wyscout (roles) and results/primary_cells.csv.
Refits the xG and xP models five times each (a few minutes).
Writes:
  results/lolo_models.csv        held-out league fit of the refitted models
  results/lolo_cells.csv         rho and interval of every cell in each held-out league
  results/lolo_summary.csv       leagues with positive rho, and replicated or not
  results/league_offset.csv      exploratory league offsets for supported and weak cells
"""

from pathlib import Path

import pandas as pd

from ratingcheck import analysis, passes, replication, season, wyscout, xg

PROCESSED = Path("data/processed")
RESULTS = Path("results")
RAW = Path("data/raw/wyscout")


def main() -> None:
    shots = pd.read_csv(PROCESSED / "shots.csv")
    p = pd.read_csv(PROCESSED / "passes.csv")
    pm = pd.read_csv(PROCESSED / "player_match.csv")
    links = pd.read_csv(PROCESSED / "matches.csv")[["playerId", "player_id", "status"]]
    ratings = pd.read_csv(PROCESSED / "ratings_fifa18.csv")
    primary_ratings = ratings[ratings["snapshot"] == "primary"]
    primary_cells = pd.read_csv(RESULTS / "primary_cells.csv")
    roles = wyscout.load_players(RAW).set_index("playerId")["role"]

    shots["xg"] = replication.leave_one_league_out(shots, xg.FEATURES, "goal", xg.new_model)
    p["xp"] = replication.leave_one_league_out(p, passes.FEATURES, "completed", passes.new_model)
    fit = []
    for league in sorted(shots["area"].unique()):
        s, q = shots[shots["area"] == league], p[p["area"] == league]
        fit.append({"league": league, "model": "xG", **xg.summary(s["goal"], s["xg"])})
        fit.append({"league": league, "model": "xP", **passes.summary(q["completed"], q["xp"])})
    fit = pd.DataFrame(fit)
    fit.to_csv(RESULTS / "lolo_models.csv", index=False, float_format="%.4f")
    print("Held-out league fit of the refitted models")
    print(fit[["league", "model", "auc", "brier"]].round(3).to_string(index=False))

    pm_lolo = replication.replace_expected(pm, shots, p)
    eligible = season.eligible_players(pm_lolo, roles)
    metrics = season.season_metrics(pm_lolo).reindex(eligible.index)
    metrics.insert(0, "group", eligible)
    table = analysis.player_table(metrics, pm_lolo, links, primary_ratings)

    league_cells = replication.per_league_cells(table)
    league_cells.to_csv(RESULTS / "lolo_cells.csv", index=False, float_format="%.4f")
    summary = replication.replication_summary(league_cells, primary_cells)
    summary.to_csv(RESULTS / "lolo_summary.csv", index=False)

    wide = league_cells.pivot_table(
        index=["id", "group"], columns="league", values="rho", sort=False
    )
    print("\nrho in each held-out league")
    print(wide.join(summary.set_index(["id", "group"])).round(3).to_string())

    # League offset on the primary metrics (no refit), exploratory.
    season_table = pd.read_csv(PROCESSED / "player_season.csv", index_col="playerId")
    base = analysis.player_table(season_table, pm, links, primary_ratings)
    offset = replication.league_offset(base, primary_cells)
    offset.to_csv(RESULTS / "league_offset.csv", index=False, float_format="%.4f")
    print(f"\nLeague offset (rating points vs {replication.REFERENCE_LEAGUE}, same metric value)")
    print(
        offset.pivot_table(index=["id", "group"], columns="league", values="offset", sort=False)
        .round(1)
        .to_string()
    )


if __name__ == "__main__":
    main()
