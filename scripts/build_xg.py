"""Fit the xG model on the five club leagues and check its calibration.

Writes:
  data/processed/shots.csv        every shot with its out-of-fold xG (not committed)
  results/xg_summary.csv          overall and per-league fit statistics
  results/xg_calibration.csv      predicted vs observed goal rate by xG decile
  results/xg_coefficients.csv     coefficients of the model fitted on all shots
"""

from pathlib import Path

import pandas as pd

from ratingcheck import wyscout, xg

RAW = Path("data/raw/wyscout")


def main() -> None:
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    shots = pd.concat(
        [xg.shots_table(wyscout.load_events(RAW, area)) for area in wyscout.LEAGUES],
        ignore_index=True,
    )
    shots["xg"] = xg.out_of_fold_xg(shots)
    shots.to_csv("data/processed/shots.csv", index=False)

    rows = [{"scope": "all", **xg.summary(shots["goal"], shots["xg"])}]
    for area, part in shots.groupby("area"):
        rows.append({"scope": area, **xg.summary(part["goal"], part["xg"])})
    summary = pd.DataFrame(rows)
    summary.to_csv("results/xg_summary.csv", index=False, float_format="%.4f")

    calib = xg.calibration_table(shots["goal"], shots["xg"])
    calib.to_csv("results/xg_calibration.csv", float_format="%.4f")

    model = xg.new_model().fit(shots[xg.FEATURES], shots["goal"])
    coefs = pd.Series(model.coef_[0], index=xg.FEATURES)
    coefs["intercept"] = model.intercept_[0]
    coefs.rename("coefficient").to_csv("results/xg_coefficients.csv", float_format="%.5f")

    print(summary.round(3).to_string(index=False))
    print()
    print(calib.round(3).to_string())


if __name__ == "__main__":
    main()
