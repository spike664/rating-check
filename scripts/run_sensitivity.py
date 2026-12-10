"""Sensitivity analyses of docs/PROTOCOL.md section 9 (items 2 to 6).

Needs the same inputs as run_analysis.py, plus data/raw/wyscout for player roles.
Writes:
  results/launch_cells.csv        full analysis with the launch snapshot (own Holm family)
  results/sensitivity_cells.csv   rho and interval of every cell under each variant
  results/range_restriction.csv   attribute spread in the sample against all outfield players
None of these change the primary labels.
"""

from pathlib import Path

import pandas as pd

from ratingcheck import analysis, season, wyscout

PROCESSED = Path("data/processed")
RESULTS = Path("results")
RAW = Path("data/raw/wyscout")


def main() -> None:
    pm = pd.read_csv(PROCESSED / "player_match.csv")
    links = pd.read_csv(PROCESSED / "matches.csv")[["playerId", "player_id", "status"]]
    ratings = pd.read_csv(PROCESSED / "ratings_fifa18.csv")
    primary = ratings[ratings["snapshot"] == "primary"]
    launch = ratings[ratings["snapshot"] == "launch"]
    ceilings = analysis.ceilings_from(pd.read_csv(RESULTS / "metric_reliability.csv"))
    roles = wyscout.load_players(RAW).set_index("playerId")["role"]
    metrics = season.season_metrics(pm)

    def season_table(min_minutes: int) -> pd.DataFrame:
        eligible = season.eligible_players(pm, roles, min_minutes)
        out = metrics.reindex(eligible.index)
        out.insert(0, "group", eligible)
        return out

    base = analysis.player_table(season_table(season.MIN_MINUTES), pm, links, primary)

    # 2. Launch snapshot: the whole primary analysis, its own Holm family.
    launch_table = analysis.player_table(season_table(season.MIN_MINUTES), pm, links, launch)
    launch_cells = analysis.label_cells(
        analysis.run_cells(launch_table, analysis.HYPOTHESES, ceilings)
    )
    launch_cells.to_csv(RESULTS / "launch_cells.csv", index=False, float_format="%.4f")
    print(f"Launch snapshot: {len(launch_table)} players, {launch_cells.attrs['tests']} tests")
    print(launch_cells["label"].value_counts().to_string())

    # 3 to 5. Minute thresholds, strict matching, team adjustment.
    parts = [
        analysis.sensitivity_cells(base, "primary"),
        analysis.sensitivity_cells(launch_table, "launch"),
    ]
    for minutes in (600, 1500):
        table = analysis.player_table(season_table(minutes), pm, links, primary)
        print(f"{minutes} minutes: {len(table)} players")
        parts.append(analysis.sensitivity_cells(table, f"min_{minutes}"))
    strict = base[base["status"] == "matched"]
    print(f"Exact date-of-birth matches only: {len(strict)} of {len(base)} players")
    parts.append(analysis.sensitivity_cells(strict, "exact_dob_only"))
    parts.append(analysis.team_centred_cells(base))
    sens = pd.concat(parts, ignore_index=True)
    sens.to_csv(RESULTS / "sensitivity_cells.csv", index=False, float_format="%.4f")

    # 6. Range restriction.
    spread = analysis.range_restriction(base, primary)
    spread.to_csv(RESULTS / "range_restriction.csv", index=False, float_format="%.4f")

    wide = sens.pivot_table(index=["id", "group"], columns="analysis", values="rho", sort=False)
    labels = launch_cells.set_index(["id", "group"])["label"].rename("launch_label")
    print("\nrho under each variant")
    print(wide.join(labels).round(3).to_string())
    print("\nAttribute spread (sd in group / sd over all outfield players)")
    print(spread.pivot(index="attribute", columns="group", values="sd_ratio").round(2).to_string())


if __name__ == "__main__":
    main()
