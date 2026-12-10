"""Fit the expected-pass-completion model on the five club leagues and check calibration.

Writes:
  data/processed/passes.csv        every open-play pass with its out-of-fold xP (not committed)
  results/xp_summary.csv           overall, per-league and per-pass-type fit statistics
  results/xp_calibration.csv       predicted vs observed completion by xP decile
"""

from pathlib import Path

import pandas as pd

from ratingcheck import passes, wyscout

RAW = Path("data/raw/wyscout")
TYPE_NAMES = {
    80: "Cross",
    81: "Hand pass",
    82: "Head pass",
    83: "High pass",
    84: "Launch",
    85: "Simple pass",
    86: "Smart pass",
}


def main() -> None:
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    p = pd.concat(
        [passes.passes_table(wyscout.load_events(RAW, area)) for area in wyscout.LEAGUES],
        ignore_index=True,
    )
    p["xp"] = passes.out_of_fold_xp(p)
    p.to_csv("data/processed/passes.csv", index=False)

    rows = [{"scope": "all", **passes.summary(p["completed"], p["xp"])}]
    for area, part in p.groupby("area"):
        rows.append({"scope": area, **passes.summary(part["completed"], part["xp"])})
    for sub, part in p.groupby("subEventId"):
        rows.append({"scope": TYPE_NAMES[sub], **passes.summary(part["completed"], part["xp"])})
    summary = pd.DataFrame(rows)
    summary.to_csv("results/xp_summary.csv", index=False, float_format="%.4f")

    calib = passes.calibration_table(p["completed"], p["xp"])
    calib.to_csv("results/xp_calibration.csv", float_format="%.4f")

    print(f"Passes with a placeholder end location: {int(p['end_unknown'].sum())}")
    print(summary.round(3).to_string(index=False))
    print()
    print(calib.round(3).to_string())


if __name__ == "__main__":
    main()
