"""Primary attribute-versus-metric analysis as fixed in docs/PROTOCOL.md.

Needs, in data/processed/: player_season.csv, player_match.csv, matches.csv and
ratings_fifa18.csv; and results/metric_reliability.csv for the noise ceilings.
Writes:
  results/primary_cells.csv        every hypothesis cell with its label
  results/primary_regression.csv   secondary model (league indicators and minutes)
  results/negative_controls.csv    the three negative controls
  results/placebo_cells.csv        the primary analysis with shuffled attributes
"""

from pathlib import Path

import pandas as pd

from ratingcheck import analysis

PROCESSED = Path("data/processed")
RESULTS = Path("results")


def load_inputs(snapshot: str = "primary") -> tuple[pd.DataFrame, dict]:
    season = pd.read_csv(PROCESSED / "player_season.csv", index_col="playerId")
    pm = pd.read_csv(PROCESSED / "player_match.csv")
    links = pd.read_csv(PROCESSED / "matches.csv")[["playerId", "player_id", "status"]]
    ratings = pd.read_csv(PROCESSED / "ratings_fifa18.csv")
    ratings = ratings[ratings["snapshot"] == snapshot]
    table = analysis.player_table(season, pm, links, ratings)
    ceilings = analysis.ceilings_from(pd.read_csv(RESULTS / "metric_reliability.csv"))
    return table, ceilings


def show(cells: pd.DataFrame) -> str:
    cols = ["id", "group", "n", "rho", "ci_low", "ci_high", "ceiling", "rho_corrected"]
    cols += [c for c in ("p_holm", "label", "opposite_sign", "clean") if c in cells]
    return cells[cols].round(3).to_string(index=False)


def main() -> None:
    table, ceilings = load_inputs("primary")
    print(f"Players in the analysis table: {len(table)}")
    print(table["group"].value_counts().to_string())

    cells = analysis.label_cells(analysis.run_cells(table, analysis.HYPOTHESES, ceilings))
    cells.to_csv(RESULTS / "primary_cells.csv", index=False, float_format="%.4f")
    print(f"\nPrimary snapshot, {cells.attrs['tests']} tests (Holm)")
    print(show(cells))
    print()
    print(cells["label"].value_counts().to_string())

    reg = analysis.regression_cells(table)
    reg.to_csv(RESULTS / "primary_regression.csv", index=False, float_format="%.4f")

    controls = analysis.control_cells(table, ceilings)
    controls.to_csv(RESULTS / "negative_controls.csv", index=False, float_format="%.4f")
    print("\nNegative controls (two-sided, clean = interval contains 0)")
    print(show(controls))

    placebo = analysis.label_cells(
        analysis.run_cells(analysis.shuffle_attributes(table), analysis.HYPOTHESES, ceilings)
    )
    placebo.to_csv(RESULTS / "placebo_cells.csv", index=False, float_format="%.4f")
    testable = placebo["label"].isin(["supported", "weak", "no evidence"])
    flagged = (placebo["label"].isin(["supported", "weak"])).sum()
    print(f"\nPlacebo: {flagged} of {testable.sum()} testable cells not 'no evidence'")


if __name__ == "__main__":
    main()
