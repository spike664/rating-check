"""Generate all summary, diagnostic and per-attribute-pair figures into results/figures/.

Needs processed tables in data/processed/ and result CSVs in results/.
"""

from pathlib import Path

import pandas as pd

from ratingcheck import analysis, figures

PROCESSED = Path("data/processed")
RESULTS = Path("results")
OUT = RESULTS / "figures"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    season = pd.read_csv(PROCESSED / "player_season.csv", index_col="playerId")
    pm = pd.read_csv(PROCESSED / "player_match.csv")
    links = pd.read_csv(PROCESSED / "matches.csv")[["playerId", "player_id", "status"]]
    ratings = pd.read_csv(PROCESSED / "ratings_fifa18.csv")
    primary_ratings = ratings[ratings["snapshot"] == "primary"]
    table = analysis.player_table(season, pm, links, primary_ratings)

    primary_cells = pd.read_csv(RESULTS / "primary_cells.csv")
    controls = pd.read_csv(RESULTS / "negative_controls.csv")
    sensitivity = pd.read_csv(RESULTS / "sensitivity_cells.csv")
    lolo_summary = pd.read_csv(RESULTS / "lolo_summary.csv")
    offsets = pd.read_csv(RESULTS / "league_offset.csv")
    xg_cal = pd.read_csv(RESULTS / "xg_calibration.csv")
    xp_cal = pd.read_csv(RESULTS / "xp_calibration.csv")

    written = [
        figures.plot_summary(primary_cells, OUT / "summary.png"),
        figures.plot_calibration(xg_cal, xp_cal, OUT / "calibration.png"),
        figures.plot_checks(controls, sensitivity, lolo_summary, OUT / "checks.png"),
        figures.plot_league_offset(offsets, OUT / "league_offset.png"),
    ]
    for pair_id, attribute, metric in analysis.HYPOTHESES:
        out_path = OUT / f"{pair_id}_{attribute}.png"
        written.append(figures.plot_pair(table, primary_cells, pair_id, attribute, metric, out_path))

    for path in written:
        print(f"Wrote {path.as_posix()}")


if __name__ == "__main__":
    main()
