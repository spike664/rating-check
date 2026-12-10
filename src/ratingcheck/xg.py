"""Expected-goals (xG) model built from Wyscout shots.

Coordinates are Wyscout percentages with every team attacking towards x = 100. They are
converted to metres on a 105 x 68 pitch, with the goal centre at (105, 34).
Penalties are excluded. Direct free-kick shots are included with their own flag.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

from ratingcheck import events as ev

PITCH_LENGTH, PITCH_WIDTH, GOAL_WIDTH = 105.0, 68.0, 7.32
FEATURES = ["distance", "angle", "distance_sq", "header", "free_kick", "header_x_distance"]


def shots_table(events: pd.DataFrame) -> pd.DataFrame:
    """Open-play shots and direct free-kick shots, with geometry, flags and outcome."""
    is_shot = events["eventId"] == ev.SHOT
    is_fk_shot = events["subEventId"] == ev.FREE_KICK_SHOT
    shots = events[is_shot | is_fk_shot].copy()
    x = shots["x_start"] / 100 * PITCH_LENGTH
    y = shots["y_start"] / 100 * PITCH_WIDTH
    dx = PITCH_LENGTH - x
    dy = (y - PITCH_WIDTH / 2).abs()
    shots["distance"] = np.hypot(dx, dy)
    # Angle subtended by the goal mouth from the shot location (radians).
    half = GOAL_WIDTH / 2
    shots["angle"] = np.abs(np.arctan2(half - dy, dx) + np.arctan2(half + dy, dx))
    shots["distance_sq"] = shots["distance"] ** 2
    shots["header"] = shots["tag_ids"].map(lambda t: ev.HEAD_BODY in t).astype(int)
    shots["free_kick"] = is_fk_shot[shots.index].astype(int)
    shots["header_x_distance"] = shots["header"] * shots["distance"]
    shots["goal"] = shots["tag_ids"].map(lambda t: ev.GOAL in t).astype(int)
    keep = ["id", "matchId", "teamId", "playerId", "area", *FEATURES, "goal"]
    return shots[keep].reset_index(drop=True)


def new_model() -> LogisticRegression:
    return LogisticRegression(max_iter=1000)


def out_of_fold_xg(shots: pd.DataFrame, n_splits: int = 5) -> pd.Series:
    """xG for every shot from a model that never saw that shot's match (grouped K-fold)."""
    pred = pd.Series(np.nan, index=shots.index)
    folds = GroupKFold(n_splits=n_splits)
    for train, test in folds.split(shots, shots["goal"], groups=shots["matchId"]):
        model = new_model().fit(shots.iloc[train][FEATURES], shots.iloc[train]["goal"])
        pred.iloc[test] = model.predict_proba(shots.iloc[test][FEATURES])[:, 1]
    return pred


def calibration_table(goal: pd.Series, xg: pd.Series, bins: int = 10) -> pd.DataFrame:
    """Shots grouped into equal-size bins of predicted xG: mean prediction vs goal rate."""
    df = pd.DataFrame({"goal": goal.values, "xg": xg.values})
    df["bin"] = pd.qcut(df["xg"], bins, labels=False, duplicates="drop")
    return df.groupby("bin").agg(
        shots=("goal", "size"), mean_xg=("xg", "mean"), goal_rate=("goal", "mean")
    )


def summary(goal: pd.Series, xg: pd.Series) -> dict:
    return {
        "shots": int(len(goal)),
        "goals": int(goal.sum()),
        "xg_total": float(xg.sum()),
        "brier": float(brier_score_loss(goal, xg)),
        "log_loss": float(log_loss(goal, xg)),
        "auc": float(roc_auc_score(goal, xg)),
    }
