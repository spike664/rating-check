# Results

This report summarizes the pre-registered analysis of FIFA 18 player attributes (28 May 2018 snapshot) against 2017/18 Wyscout match event metrics across the English, French, German, Italian and Spanish top divisions, following [PROTOCOL.md](PROTOCOL.md) and [METRICS.md](METRICS.md).

## 1. Sample and matching

- **Eligible players:** 1,513 outfield players with at least 900 league minutes in Wyscout (`DATA_SOURCES.md`).
- **Primary snapshot (28 May 2018, update 72):** 1,506 matched players (99.5%): 601 defenders, 586 midfielders, 319 forwards. Seven eligible players dropped from the SoFIFA database before 28 May 2018 are excluded per protocol.
- **Launch snapshot (18 September 2017, update 2):** 1,493 matched players: 593 defenders, 584 midfielders, 316 forwards.

## 2. Difficulty models and noise ceilings

Both difficulty models are well calibrated out of fold across 5 match-grouped folds (`results/xg_summary.csv`, `results/xp_summary.csv`):

- **Shot model (xG):** 42,499 open-play and direct free-kick shots (4,397 goals; summed xG 4,395.9), AUC 0.775, Brier 0.0806, log loss 0.2818.
- **Expected pass model (xP):** 1,565,356 passes (82.8% completed; summed xP 1,296,467.8 vs 1,296,476 completed), AUC 0.862, Brier 0.0945, log loss 0.3114.

![Out-of-fold calibration of the xG and xP models](../results/figures/calibration.png)

Split-half reliability (`results/metric_reliability.csv`) establishes each metric's noise ceiling before any rating is joined. Six of the 33 cells fall below the 0.50 ceiling threshold and are marked **noise-limited** without hypothesis testing: `finishing` for midfielders (0.000) and forwards (0.412), `crossing` for midfielders (0.075) and forwards (0.364), and `gdef_win` for forwards (0.458, affecting H7 and H8). This leaves 27 testable cells in the primary Holm family.

## 3. Primary hypothesis results

Across the 33 hypothesis cells (`results/primary_cells.csv`, `results/results_table.csv`):

- **15 supported** (Holm-adjusted *p* < 0.05 and noise-corrected Spearman *rho* >= 0.30)
- **6 weak** (Holm-adjusted *p* < 0.05 and noise-corrected *rho* < 0.30)
- **6 no evidence** (Holm-adjusted *p* >= 0.05; 2 of these have a 95% bootstrap interval entirely below 0 and are marked **opposite sign**)
- **6 noise-limited** (noise ceiling < 0.50)
- **0 not enough data** (minimum sample size among all cells is 170)

![Summary of primary results across all 33 cells](../results/figures/summary.png)

| ID | Attribute | Metric | Group | n | rho (95% CI) | Ceiling | rho_corr | p_holm | Label | Secondary beta | LOLO (+/5) | Launch label |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| H1 | `attacking_finishing` | `finishing` | DF | 288 | +0.151 (+0.028, +0.265) | 0.526 | +0.287 | 0.0472 | weak | +0.128 | 4/5 (rep) | no evidence |
| H1 | `attacking_finishing` | `finishing` | MD | 522 | +0.203 (+0.120, +0.281) | 0.000 | — | — | noise-limited | +0.224 | 5/5 | noise-limited |
| H1 | `attacking_finishing` | `finishing` | FW | 316 | +0.423 (+0.323, +0.515) | 0.412 | +1.028 | — | noise-limited | +0.331 | 5/5 | noise-limited |
| H2 | `attacking_short_passing` | `short_passing` | DF | 601 | +0.178 (+0.102, +0.254) | 0.848 | +0.209 | 0.0027 | weak | +0.183 | 5/5 (rep) | weak |
| H2 | `attacking_short_passing` | `short_passing` | MD | 586 | +0.387 (+0.311, +0.459) | 0.865 | +0.447 | 0.0027 | supported | +0.451 | 5/5 (rep) | supported |
| H2 | `attacking_short_passing` | `short_passing` | FW | 318 | +0.394 (+0.296, +0.490) | 0.813 | +0.485 | 0.0027 | supported | +0.474 | 5/5 (rep) | supported |
| H3 | `skill_long_passing` | `long_passing` | DF | 599 | +0.112 (+0.032, +0.187) | 0.547 | +0.205 | 0.0315 | weak | +0.101 | 5/5 (rep) | weak |
| H3 | `skill_long_passing` | `long_passing` | MD | 554 | +0.237 (+0.151, +0.322) | 0.583 | +0.407 | 0.0027 | supported | +0.256 | 5/5 (rep) | supported |
| H3 | `skill_long_passing` | `long_passing` | FW | 170 | +0.334 (+0.180, +0.461) | 0.531 | +0.629 | 0.0027 | supported | +0.353 | 5/5 (rep) | supported |
| H4 | `attacking_crossing` | `crossing` | DF | 289 | +0.042 (-0.078, +0.157) | 0.519 | +0.081 | 1.0000 | no evidence | +0.039 | 2/5 | no evidence |
| H4 | `attacking_crossing` | `crossing` | MD | 328 | -0.018 (-0.136, +0.095) | 0.075 | -0.235 | — | noise-limited | -0.004 | 1/5 | noise-limited |
| H4 | `attacking_crossing` | `crossing` | FW | 202 | +0.082 (-0.058, +0.215) | 0.365 | +0.225 | — | noise-limited | +0.052 | 3/5 | noise-limited |
| H5 | `skill_dribbling` | `gatt_win` | DF | 461 | -0.314 (-0.393, -0.231) | 0.647 | -0.485 | 1.0000 | no evidence (opp.) | -0.288 | 0/5 | no evidence (opp.) |
| H5 | `skill_dribbling` | `gatt_win` | MD | 575 | -0.007 (-0.091, +0.079) | 0.724 | -0.010 | 1.0000 | no evidence | -0.030 | 2/5 | no evidence |
| H5 | `skill_dribbling` | `gatt_win` | FW | 319 | +0.567 (+0.479, +0.639) | 0.871 | +0.651 | 0.0027 | supported | +0.561 | 5/5 (rep) | supported |
| H6 | `skill_ball_control` | `gatt_win` | DF | 461 | -0.181 (-0.269, -0.092) | 0.647 | -0.280 | 1.0000 | no evidence (opp.) | -0.202 | 0/5 | no evidence (opp.) |
| H6 | `skill_ball_control` | `gatt_win` | MD | 575 | +0.076 (-0.003, +0.155) | 0.724 | +0.106 | 0.2016 | no evidence | +0.056 | 5/5 | no evidence |
| H6 | `skill_ball_control` | `gatt_win` | FW | 319 | +0.415 (+0.316, +0.507) | 0.871 | +0.477 | 0.0027 | supported | +0.401 | 5/5 (rep) | supported |
| H7 | `defending_standing_tackle` | `gdef_win` | DF | 600 | +0.347 (+0.276, +0.416) | 0.769 | +0.452 | 0.0027 | supported | +0.400 | 5/5 (rep) | supported |
| H7 | `defending_standing_tackle` | `gdef_win` | MD | 585 | +0.371 (+0.297, +0.442) | 0.683 | +0.542 | 0.0027 | supported | +0.318 | 5/5 (rep) | supported |
| H7 | `defending_standing_tackle` | `gdef_win` | FW | 311 | +0.194 (+0.083, +0.309) | 0.458 | +0.424 | — | noise-limited | +0.217 | 4/5 | noise-limited |
| H8 | `defending_sliding_tackle` | `gdef_win` | DF | 600 | +0.189 (+0.110, +0.266) | 0.769 | +0.246 | 0.0027 | weak | +0.247 | 5/5 (rep) | weak |
| H8 | `defending_sliding_tackle` | `gdef_win` | MD | 585 | +0.365 (+0.291, +0.439) | 0.683 | +0.535 | 0.0027 | supported | +0.340 | 5/5 (rep) | supported |
| H8 | `defending_sliding_tackle` | `gdef_win` | FW | 311 | +0.250 (+0.143, +0.348) | 0.458 | +0.545 | — | noise-limited | +0.272 | 5/5 | noise-limited |
| H9 | `attacking_heading_accuracy` | `air_win` | DF | 587 | +0.521 (+0.461, +0.580) | 0.763 | +0.683 | 0.0027 | supported | +0.526 | 5/5 (rep) | supported |
| H9 | `attacking_heading_accuracy` | `air_win` | MD | 528 | +0.524 (+0.458, +0.583) | 0.870 | +0.602 | 0.0027 | supported | +0.514 | 5/5 (rep) | supported |
| H9 | `attacking_heading_accuracy` | `air_win` | FW | 305 | +0.431 (+0.329, +0.522) | 0.834 | +0.517 | 0.0027 | supported | +0.441 | 5/5 (rep) | supported |
| H10 | `power_jumping` | `air_win` | DF | 587 | +0.179 (+0.094, +0.259) | 0.763 | +0.235 | 0.0027 | weak | +0.111 | 5/5 (rep) | weak |
| H10 | `power_jumping` | `air_win` | MD | 528 | +0.330 (+0.252, +0.409) | 0.870 | +0.379 | 0.0027 | supported | +0.329 | 5/5 (rep) | supported |
| H10 | `power_jumping` | `air_win` | FW | 305 | +0.144 (+0.027, +0.253) | 0.834 | +0.173 | 0.0472 | weak | +0.126 | 5/5 (rep) | no evidence |
| H11 | `mentality_aggression` | `fouls_p90` | DF | 601 | +0.031 (-0.049, +0.112) | 0.810 | +0.039 | 1.0000 | no evidence | +0.061 | 3/5 | no evidence |
| H11 | `mentality_aggression` | `fouls_p90` | MD | 586 | +0.356 (+0.283, +0.426) | 0.883 | +0.403 | 0.0027 | supported | +0.392 | 5/5 (rep) | supported |
| H11 | `mentality_aggression` | `fouls_p90` | FW | 319 | +0.281 (+0.175, +0.380) | 0.902 | +0.311 | 0.0027 | supported | +0.315 | 5/5 (rep) | weak |

### Per-hypothesis figures

- [H1: Finishing vs Goals - xG per shot](../results/figures/H1_attacking_finishing.png)
- [H2: Short Passing vs Completed - xP per short pass](../results/figures/H2_attacking_short_passing.png)
- [H3: Long Passing vs Completed - xP per long pass](../results/figures/H3_skill_long_passing.png)
- [H4: Crossing vs Completed - xP per cross](../results/figures/H4_attacking_crossing.png)
- [H5: Dribbling vs Ground attacking duel win rate](../results/figures/H5_skill_dribbling.png)
- [H6: Ball Control vs Ground attacking duel win rate](../results/figures/H6_skill_ball_control.png)
- [H7: Standing Tackle vs Ground defending duel win rate](../results/figures/H7_defending_standing_tackle.png)
- [H8: Sliding Tackle vs Ground defending duel win rate](../results/figures/H8_defending_sliding_tackle.png)
- [H9: Heading Accuracy vs Air duel win rate](../results/figures/H9_attacking_heading_accuracy.png)
- [H10: Jumping vs Air duel win rate](../results/figures/H10_power_jumping.png)
- [H11: Aggression vs Fouls per 90 minutes](../results/figures/H11_mentality_aggression.png)

### Key patterns by construct

1. **Aerial ability (H9, H10):** `attacking_heading_accuracy` shows the most consistent alignment across the pitch (`rho` = +0.521 in defenders, +0.524 in midfielders, +0.431 in forwards; noise-corrected +0.517 to +0.683). `power_jumping` also correlates positively with `air_win`, strongly in midfielders (+0.330) and weakly in defenders (+0.179) and forwards (+0.144).
2. **Passing above expected (H2, H3, H4):** `attacking_short_passing` and `skill_long_passing` track pass completion over expected in midfielders (+0.387, +0.237) and forwards (+0.394, +0.334), with weaker links in defenders (+0.178, +0.112). In defenders, team-centring drops `H2` from +0.178 to -0.087, indicating that part of the defender short-passing signal reflects team possession/quality differences. `attacking_crossing` shows no detectable link in defenders (+0.042) and is noise-limited in midfielders (ceiling 0.075) and forwards (ceiling 0.365).
3. **Finishing (H1):** Over a single season, finishing over expected has a low split-half ceiling (0.000 in midfielders, 0.412 in forwards, 0.526 in defenders). In forwards, `attacking_finishing` tracks `finishing` at +0.423 (+0.323, +0.515), right at the metric's noise ceiling, and is classified as noise-limited by the pre-registered cutoff (< 0.50).
4. **Dribbling and ball control vs ground attacking duels (H5, H6):** In forwards, both `skill_dribbling` (+0.567) and `skill_ball_control` (+0.415) track `gatt_win` strongly. In midfielders, neither reaches significance. In defenders, both show the **opposite sign** (`rho` = -0.314 and -0.181), consistent with sub-role differences: ball-playing full-backs/wing-backs carry higher dribbling ratings but contest more contested wide duels than centre-backs shielding the ball under pressure.
5. **Tackling (H7, H8) and aggression (H11):** `defending_standing_tackle` tracks `gdef_win` in defenders (+0.347) and midfielders (+0.371), while `defending_sliding_tackle` is weak in defenders (+0.189) and supported in midfielders (+0.365); both are noise-limited in forwards (ceiling 0.458). `mentality_aggression` tracks `fouls_p90` in midfielders (+0.356) and forwards (+0.281), with no evidence in defenders (+0.031).

## 4. Negative controls and placebo

- **Shuffled-player placebo (`results/placebo_cells.csv`):** With attributes randomly permuted within each group, **0 of 27 testable cells** are flagged as `supported` or `weak` (all 27 return `no evidence`; smallest `p_holm` = 0.4293).
- **Negative controls (`results/negative_controls.csv`):** Only **3 of 9** negative-control cells are clean (`N1` forwards +0.017, `N2` forwards +0.029, `N3` defenders +0.052). Six cells show significant negative associations:
  - `N1` (`skill_fk_accuracy` vs `gdef_win`): -0.251 in defenders, -0.156 in midfielders.
  - `N2` (`mentality_penalties` vs `air_win`): -0.099 in defenders, -0.147 in midfielders.
  - `N3` (`skill_curve` vs `fouls_p90`): -0.264 in midfielders, -0.384 in forwards.

These non-clean controls are consistent with sub-role differentiation inside broad position groups (for example, attacking/set-piece specialists within midfielders and forwards commit fewer fouls and contest fewer defensive duels than ball-winners and target strikers). This caveat applies whenever interpreting H7, H8, H9, H10 and H11 across unadjusted within-group correlations.

![Negative controls and sensitivity heatmap across definitions](../results/figures/checks.png)

## 5. Replication, sensitivity and range restriction

- **Leave-one-league-out replication (`results/lolo_summary.csv`, `results/lolo_cells.csv`):** All **21 of 21** supported or weak primary cells replicate across held-out leagues (20 have positive `rho` in 5/5 leagues; `H1` defender is positive in 4/5 leagues). Refitted out-of-league xG and xP models maintain stable fit (`results/lolo_models.csv`: xG AUC 0.764–0.781, xP AUC 0.854–0.866).
- **Launch snapshot (`results/launch_cells.csv`):** Using the 18 September 2017 snapshot produces 14 supported, 5 weak, 8 no evidence, and 6 noise-limited cells. Correlations are generally slightly smaller than in the May 2018 snapshot (for example, `H1` forwards drops from +0.423 to +0.263, and `H5` forwards from +0.567 to +0.538), consistent with ratings updating over the season to reflect observed form.
- **Minute thresholds and strict matching (`results/sensitivity_cells.csv`):** Results are stable at 600+ minutes, 1,500+ minutes (where supported correlations often rise modestly, e.g. `H2` MD +0.470, `H5` FW +0.608), and when restricting to exact date-of-birth matches (`exact_dob_only`).
- **Team centring (`results/sensitivity_cells.csv`):** Centring both variables on team-by-group means preserves `H5`/`H6` forwards (+0.611, +0.423), `H7`/`H8` defenders and midfielders (+0.205 to +0.409), `H9` across all groups (+0.419 to +0.555), and `H11` midfielders/forwards (+0.398, +0.350), while eliminating `H2` defenders (-0.087) and shrinking `H2` midfielders (+0.131) and forwards (+0.181).
- **Range restriction (`results/range_restriction.csv`):** Elite top-5-league players occupy narrow attribute bands compared with all outfield players in FIFA 18—most sharply in `defending_standing_tackle` for defenders (SD 4.89 vs 19.37 overall, ratio 0.25), `defending_sliding_tackle` for defenders (SD 5.05 vs 19.36, ratio 0.26), and `attacking_finishing` for forwards (SD 6.87 vs 16.43, ratio 0.42)—which mechanically compresses observable correlations.

## 6. Exploratory league offsets

![Exploratory league offset for supported cells](../results/figures/league_offset.png)

For each supported or weak cell (`results/league_offset.csv`), regressing attribute points on standardized metric performance and league indicators (England = 0) shows negative point offsets for France in most supported cells (for example, -3.7 points on `H7` DF standing tackle and -9.5 points on `H11` FW aggression) and a +5.7 to +7.1 point positive offset for Italy on midfielder tackling (`H7`, `H8`). As fixed in [PROTOCOL.md](PROTOCOL.md), these offsets **cannot** be interpreted as rating bias: leagues differ in average player quality, opponent strength and tactical style, and those differences are confounded with the league indicators.
