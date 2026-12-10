# Analysis protocol

This protocol fixes the question, data, hypotheses, statistics and decision rules of the
study **before any FIFA attribute is compared with any real-world metric**. It is committed
to the repository before the analysis code is written. Nothing below may be changed after
that commit. Any later change is added, with its date and reason, to the Deviations section
at the end, and the original text stays as it is.

What was already known when this was written: the matching results (`DATA_SOURCES.md`,
section 3), the shot and pass models, and the distribution and split-half reliability of
every real-world metric (`docs/METRICS.md`, `results/metric_reliability.csv`,
`results/metric_distribution.csv`). No attribute values had been joined to any metric.

## 1. Question

In the 2017/18 season of the English, Spanish, Italian, German and French first divisions,
do players with a higher FIFA 18 rating for an attribute do more of the matching thing in
real matches, after adjusting for how hard each action was?

Attributes are designed to describe ability, not to equal match output. A weak link is a
finding about how well match data and the rating track each other, not a claim that the
rating is wrong.

Out of scope: pace, acceleration, strength, stamina and other physical attributes (no
tracking data), goalkeepers, and any season other than 2017/18.

## 2. Data

- **Real world:** Wyscout public event data (Pappalardo et al. 2019), the five club leagues
  only. World Cup 2018 and Euro 2016 are not used (section 10).
- **Game:** FIFA 18 rows of the Leone player dataset, all-updates release.
  - **Primary snapshot:** the last FIFA 18 update on or before 30 May 2018, which is update
    72 of 28 May 2018 (18,039 players). It reflects the end of the season and asks whether
    ratings *reflect* the season.
  - **Launch snapshot:** update 2 of 18 September 2017 (17,928 players). It asks whether
    ratings set before the season *predicted* it.
- **Link:** the Wyscout to SoFIFA matching in `src/ratingcheck/matching.py` as committed,
  with the rules and results in `DATA_SOURCES.md` section 3 (98.2% of players overall,
  99.5% of the 900-minute sample). Unmatched players are dropped.

## 3. Players and groups

- **Eligible:** outfield players with at least 900 minutes summed over the five leagues
  (`docs/METRICS.md` section 1). Goalkeepers are excluded.
- **Position group:** Wyscout role: defender (DF), midfielder (MD), forward (FW). Every
  analysis is run within a group.
- **League and team of a player:** the league and the team in which they played the most
  minutes.
- **Analysis sample of a cell:** eligible players in the group who are matched, have the
  attribute in the snapshot, and have the metric (enough opportunities, `docs/METRICS.md`
  section 5).

## 4. Real-world metrics

As defined in `docs/METRICS.md`: `finishing`, `short_passing`, `long_passing`, `crossing`,
`gatt_win`, `gdef_win`, `air_win`, `fouls_p90`. All are rates or differences from
expected, never raw counts.

## 5. Hypotheses

Each hypothesis pairs one FIFA attribute (Leone column name) with one metric. Every
hypothesis is tested in all three position groups. The expected sign is positive for every
pair: a higher rating goes with a higher metric value. For aggression, "higher" means more
fouls per 90.

| ID | Attribute | Metric |
|---|---|---|
| H1 | `attacking_finishing` | `finishing` |
| H2 | `attacking_short_passing` | `short_passing` |
| H3 | `skill_long_passing` | `long_passing` |
| H4 | `attacking_crossing` | `crossing` |
| H5 | `skill_dribbling` | `gatt_win` |
| H6 | `skill_ball_control` | `gatt_win` |
| H7 | `defending_standing_tackle` | `gdef_win` |
| H8 | `defending_sliding_tackle` | `gdef_win` |
| H9 | `attacking_heading_accuracy` | `air_win` |
| H10 | `power_jumping` | `air_win` |
| H11 | `mentality_aggression` | `fouls_p90` |

This gives 33 cells (11 hypotheses x 3 groups).

### 5.1 Negative controls

Pairs with no direct link between what the attribute describes and what the metric counts.
They are run in all three groups, tested two-sided, and kept out of the Holm family.

| ID | Attribute | Metric |
|---|---|---|
| N1 | `skill_fk_accuracy` | `gdef_win` |
| N2 | `mentality_penalties` | `air_win` |
| N3 | `skill_curve` | `fouls_p90` |

A control is **clean** if its 95% bootstrap interval contains 0. A control that is not
clean is reported as a sign that a broad factor (overall quality, or sub-role inside a
group such as full-back against centre-back) moves attributes and metrics together. The
hypotheses with the same metric are then discussed with that caveat. The labels in
section 8 are not changed.

### 5.2 Shuffled-player placebo

The primary analysis is rerun once with attribute values shuffled among the players of
each group (seed 2018). Every cell should then come out as "no evidence". The number of
cells that do not is reported.

## 6. Statistics

- **Effect:** Spearman rank correlation (rho) between attribute and metric within the
  analysis sample of a cell. Ties get average ranks.
- **Interval:** 95% percentile bootstrap over players, 2,000 resamples, seed 2018.
- **Test:** one-sided permutation test of rho > 0, 10,000 permutations of the attribute
  within the cell, seed 2018. p = (1 + number of permuted rho >= observed) / 10,001.
- **Multiple testing:** Holm correction at family-wise 0.05 over every testable cell
  (section 7) of the primary snapshot. The number of tests is reported. The launch
  snapshot is a separate family with its own Holm correction.
- **Noise ceiling:** the ceiling of the metric in that group, from
  `results/metric_reliability.csv` as committed in 49b40c6 (900-minute sample). Every rho
  is reported next to its ceiling.
- **Noise-corrected rho:** rho / ceiling. The attribute is treated as measured without
  error, so this is an upper estimate of the correction. Values above 1 are reported as
  they are.
- **Secondary model:** within each group, least-squares regression of the metric
  (standardized) on the attribute (standardized), league indicators and log minutes. The
  attribute coefficient and its 95% player-bootstrap interval (2,000 resamples, seed 2018)
  are reported. It does not change any label.

## 7. Which cells are tested

- **Not enough data:** fewer than 100 players in the analysis sample.
- **Noise-limited:** ceiling below 0.50. rho and its interval are still reported, but the
  cell is not tested and is not in the Holm family.
- Every other cell is **testable**.

With the committed ceilings, 6 cells are noise-limited before any result is seen:
finishing for midfielders (0.000) and forwards (0.412), crossing for midfielders (0.075)
and forwards (0.364), and ground defending duels for forwards (0.458), which affects H7
and H8. That leaves 27 testable cells, unless a cell turns out to be "not enough data".

## 8. Outcome labels

Every cell gets exactly one label:

| Label | Rule |
|---|---|
| not enough data | fewer than 100 players |
| noise-limited | ceiling below 0.50 |
| supported | Holm-adjusted p < 0.05 and noise-corrected rho >= 0.30 |
| weak | Holm-adjusted p < 0.05 and noise-corrected rho < 0.30 |
| no evidence | Holm-adjusted p >= 0.05 |

A "no evidence" cell whose 95% interval lies entirely below 0 is also marked "opposite
sign". Every cell is reported, whatever its label.

## 9. Replication and sensitivity

None of these change the primary labels. Each is reported in full next to the primary
table.

1. **Leave one league out.** For each league in turn, the xG and xP models are refitted on
   the other four leagues and used to score every shot and pass of the held-out league.
   Metrics are rebuilt, and rho is computed for players whose main league is the held-out
   league. A supported or weak cell is called **replicated** if rho is positive in at
   least 4 of the 5 held-out leagues. Per-league samples are small, so intervals are shown
   but no per-league labels are given.
2. **Launch snapshot.** The whole primary analysis with the update 2 ratings, labelled
   "launch snapshot (prediction)", with its own Holm family.
3. **Minute threshold.** 600 and 1,500 minutes instead of 900, with rho and intervals
   only.
4. **Matching strictness.** Only players matched by exact date of birth (pass 1).
5. **Team adjustment.** Attribute and metric are each centred on the mean of the
   player's team within the group, and rho is computed on the centred values. This checks
   whether team style (for example a dominant team giving its defenders fewer and easier
   duels) drives a result.
6. **Range restriction.** The standard deviation of each attribute in the analysis sample
   is reported next to its standard deviation over all outfield players in the primary
   snapshot.

## 10. Not run

- **Euro 2016 with FIFA 17** and **World Cup 2018.** A team plays at most 7 matches in
  these tournaments, so no player can reach the 900-minute threshold, and split-half
  reliability over 3 or 4 matches would be close to zero. They are left out rather than run
  with changed rules.

## 11. League offset (exploratory)

For each supported or weak cell, the attribute (in rating points) is regressed on the
metric (standardized within group) and league indicators, with England as reference. The
league coefficients and their bootstrap intervals are reported. A league gap is **not**
read as bias: leagues differ in real player quality, opponent quality and style, and these
cannot be separated here.

## 12. Reproducibility

Python 3.12.10, dependency versions pinned in `pyproject.toml`, every random step seeded
(2018 for the analysis, 0 for the pass model), and the full analysis run by one command.
A rerun must give identical numbers.

## 13. Claims

Allowed: "In 2017/18 top-five-league data, attribute X tracked metric Y with rho r (95%
interval), against a noise ceiling of c." "Attribute Z showed no detectable link."
"Noise-limited" or "not enough data" for a cell.

Not made: that ratings are wrong or biased, causal statements, statements about physical
attributes, or statements about other seasons.

## Deviations

None yet.
