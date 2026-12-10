# Real-world metrics

This file defines every real-world metric used in the study, the models behind them, and
the data quirks they handle. The code is in `src/ratingcheck/` (`xg.py`, `passes.py`,
`metrics.py`, `season.py`). Numbers are from the 2017/18 season of the five club leagues
(England, France, Germany, Italy, Spain). World Cup 2018 and Euro 2016 are not used.

## 1. Minutes

Minutes come from the match lineups. A starter plays from minute 0, a substitute from the
minute they come on. A player stops at the earlier of being substituted off or sent off, or
at the end of the match. Stoppage time is not counted: every match is 90 minutes, so a red
card or substitution in added time counts as the full 90.

## 2. Shot model (xG)

- **Shots used:** open-play shots and direct free-kick shots. Penalties are excluded (they
  are free kicks of sub-type 35 in Wyscout and never enter the shot table). Own goals are
  not shots.
- **Features:** distance to the goal centre, angle subtended by the goal mouth, distance
  squared, header flag (body-part tag 403), direct free-kick flag, and header x distance.
  Coordinates are converted from Wyscout percentages to metres on a 105 x 68 pitch.
- **Model:** logistic regression. Every shot is scored by a model fitted on other matches
  only (5 folds, grouped by match), so a player's own shots never train the value they are
  judged against.
- **Checks:** 42,499 shots, 4,397 goals, 4,395.9 summed xG, AUC 0.775, calibrated within
  each decile (`results/xg_summary.csv`, `results/xg_calibration.csv`).

## 3. Expected pass model (xP)

- **Passes used:** every Wyscout pass event (simple, high, smart, launch, cross, head and
  hand passes). Completed means the pass carries the "accurate" tag (1801).
- **Features:** start and end x, y in metres, length, forward distance, angle, and pass
  type as a categorical feature.
- **Placeholder end points.** Wyscout records the end of some unsuccessful passes, mostly
  blocked or overhit crosses, at the corner points (0, 0) or (100, 100). These are not real
  locations. For those 14,894 passes the end coordinates, length and angle are set to
  missing and an `end_unknown` flag is set, so the model treats them as their own case.
- **Model:** histogram gradient boosting (`random_state` 0, no early stopping, so reruns
  give identical values). Scored out of fold as for xG (5 folds, grouped by match).
- **Checks:** 1,565,356 passes, 82.8% completed, AUC 0.862, calibration within 0.003 in
  every decile (`results/xp_summary.csv`, `results/xp_calibration.csv`).

## 4. Per player-match counts

Events with no player (player id 0) are dropped. For each player in each match:

| Count | Definition |
|---|---|
| Ground attacking duels won / lost | Duel sub-type "Ground attacking duel", tag 703 won or 701 lost |
| Ground defending duels won / lost | Duel sub-type "Ground defending duel", same tags |
| Air duels won / lost | Duel sub-type "Air duel", same tags |
| Fouls | Foul sub-types Foul, Late card foul, Out of game foul, Violent foul |
| Shots, non-penalty goals, non-penalty xG | From the shot table in section 2 |
| Short passes | Simple, high, smart passes and launches shorter than 30 m |
| Long passes | The same pass types, 30 m or longer |
| Crosses | Cross sub-type, any length, including placeholder end points |

Each pass group records passes, completed passes and summed xP.
A non-cross pass with a placeholder end point has no known length, so it is counted as
neither short nor long.

Not counted: duels tagged neutral (702), loose-ball duels, hand fouls, protests, simulation,
time-wasting fouls, head passes and hand passes.

## 5. Season metrics

Counts are summed over a player's league matches, then turned into rates:

| Metric | Formula | Minimum opportunities |
|---|---|---|
| `finishing` | (non-penalty goals - non-penalty xG) / shots | 10 shots |
| `short_passing` | (completed - xP) / short passes | 100 short passes |
| `long_passing` | (completed - xP) / long passes | 30 long passes |
| `crossing` | (completed - xP) / crosses | 20 crosses |
| `gatt_win` | won / (won + lost), ground attacking duels | 20 duels |
| `gdef_win` | won / (won + lost), ground defending duels | 20 duels |
| `air_win` | won / (won + lost), air duels | 20 duels |
| `fouls_p90` | fouls / minutes x 90 | none |

A metric is left missing for a player below the minimum. Every metric is a rate or a
difference from expected, never a raw count, so it does not grow with playing time.

## 6. Eligible players and position groups

- Outfield players with at least 900 minutes summed over the five leagues. Goalkeepers are
  excluded.
- Position group from the Wyscout player role: DF defender, MD midfielder, FW forward.
- Result: 1,513 eligible players (603 defenders, 590 midfielders, 320 forwards).

## 7. Noise ceilings

Each player's matches are put in date order and split into odd and even matches. Every
metric is computed on each half (minimum opportunities halved), the two halves are
rank-correlated across players (Spearman), and the Spearman-Brown formula gives the
reliability of a full season: 2r / (1 + r). The noise ceiling is the square root of the
reliability, taken as 0 when the reliability is negative. It is the highest correlation the
metric could show with any perfectly measured quantity.

Ceilings for the 900-minute sample (`results/metric_reliability.csv`):

| Metric | All | Defenders | Midfielders | Forwards |
|---|---|---|---|---|
| finishing | 0.355 | 0.526 | 0.000 | 0.412 |
| short_passing | 0.893 | 0.848 | 0.865 | 0.813 |
| long_passing | 0.577 | 0.547 | 0.583 | 0.531 |
| crossing | 0.390 | 0.519 | 0.075 | 0.364 |
| gatt_win | 0.835 | 0.647 | 0.724 | 0.871 |
| gdef_win | 0.803 | 0.769 | 0.683 | 0.458 |
| air_win | 0.905 | 0.763 | 0.870 | 0.834 |
| fouls_p90 | 0.877 | 0.810 | 0.883 | 0.902 |

The spread of every metric per group is in `results/metric_distribution.csv`.

## 8. Known limits

- Wyscout tags are coded by trained analysts, but the dataset paper gives no measured error
  rate for them.
- There is no tracking data, so nothing here measures pace, strength or stamina.
- One season per player. Finishing and crossing in particular have too few attempts in one
  season to rank players reliably, which the ceilings above show.
