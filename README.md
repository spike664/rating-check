# Rating Check

**Do the attribute ratings in EA's FIFA 18 game track what players actually do in real football matches?**

Rating Check tests 11 pre-registered attribute-to-action pairs across 1,506 outfield players from the 2017/18 English, French, German, Italian and Spanish first divisions, comparing FIFA 18 attributes (28 May 2018 SoFIFA snapshot) against difficulty-adjusted metrics built from Wyscout public match events.

![Summary of primary results across 33 hypothesis cells](results/figures/summary.png)

## Summary of findings

Across 33 pre-specified cells (11 attribute-metric pairs x 3 position groups), 6 cells are excluded from hypothesis testing as **noise-limited** (split-half noise ceiling below 0.50). Among the remaining 27 testable cells (Holm family-wise alpha = 0.05):

- **15 supported** (Holm *p* < 0.05 and noise-corrected Spearman *rho* >= 0.30)
- **6 weak** (Holm *p* < 0.05 and noise-corrected *rho* < 0.30)
- **6 no evidence** (Holm *p* >= 0.05, including 2 **opposite-sign** cells where the 95% bootstrap interval lies entirely below 0)

All 21 supported or weak cells replicate in leave-one-league-out checks (positive *rho* in at least 4 of 5 held-out leagues), and 0 of 27 testable cells appear significant in a shuffled-player placebo. At the same time, 6 of 9 negative controls are not clean, showing that sub-role differences inside broad position groups (such as full-backs vs centre-backs, or holding vs attacking midfielders) confound unadjusted within-group comparisons.

## Results table

*DF = defenders, MD = midfielders, FW = forwards. `rho` is within-group Spearman correlation with 95% player-bootstrap CI; `Ceiling` is the square root of split-half Spearman-Brown reliability.*

| ID | FIFA 18 attribute | Real-world metric | Group | n | rho (95% CI) | Ceiling | Label |
|---|---|---|---:|---:|---:|---:|---|
| H1 | Finishing | Goals - xG per shot | DF | 288 | +0.15 (+0.03, +0.27) | 0.53 | weak |
| H1 | Finishing | Goals - xG per shot | MD | 522 | +0.20 (+0.12, +0.28) | 0.00 | noise-limited |
| H1 | Finishing | Goals - xG per shot | FW | 316 | +0.42 (+0.32, +0.52) | 0.41 | noise-limited |
| H2 | Short Passing | Completed - xP per short pass | DF | 601 | +0.18 (+0.10, +0.25) | 0.85 | weak |
| H2 | Short Passing | Completed - xP per short pass | MD | 586 | +0.39 (+0.31, +0.46) | 0.86 | supported |
| H2 | Short Passing | Completed - xP per short pass | FW | 318 | +0.39 (+0.30, +0.49) | 0.81 | supported |
| H3 | Long Passing | Completed - xP per long pass | DF | 599 | +0.11 (+0.03, +0.19) | 0.55 | weak |
| H3 | Long Passing | Completed - xP per long pass | MD | 554 | +0.24 (+0.15, +0.32) | 0.58 | supported |
| H3 | Long Passing | Completed - xP per long pass | FW | 170 | +0.33 (+0.18, +0.46) | 0.53 | supported |
| H4 | Crossing | Completed - xP per cross | DF | 289 | +0.04 (-0.08, +0.16) | 0.52 | no evidence |
| H4 | Crossing | Completed - xP per cross | MD | 328 | -0.02 (-0.14, +0.10) | 0.08 | noise-limited |
| H4 | Crossing | Completed - xP per cross | FW | 202 | +0.08 (-0.06, +0.21) | 0.36 | noise-limited |
| H5 | Dribbling | Ground attacking duel win rate | DF | 461 | -0.31 (-0.39, -0.23) | 0.65 | no evidence (opposite sign) |
| H5 | Dribbling | Ground attacking duel win rate | MD | 575 | -0.01 (-0.09, +0.08) | 0.72 | no evidence |
| H5 | Dribbling | Ground attacking duel win rate | FW | 319 | +0.57 (+0.48, +0.64) | 0.87 | supported |
| H6 | Ball Control | Ground attacking duel win rate | DF | 461 | -0.18 (-0.27, -0.09) | 0.65 | no evidence (opposite sign) |
| H6 | Ball Control | Ground attacking duel win rate | MD | 575 | +0.08 (-0.00, +0.15) | 0.72 | no evidence |
| H6 | Ball Control | Ground attacking duel win rate | FW | 319 | +0.42 (+0.32, +0.51) | 0.87 | supported |
| H7 | Standing Tackle | Ground defending duel win rate | DF | 600 | +0.35 (+0.28, +0.42) | 0.77 | supported |
| H7 | Standing Tackle | Ground defending duel win rate | MD | 585 | +0.37 (+0.30, +0.44) | 0.68 | supported |
| H7 | Standing Tackle | Ground defending duel win rate | FW | 311 | +0.19 (+0.08, +0.31) | 0.46 | noise-limited |
| H8 | Sliding Tackle | Ground defending duel win rate | DF | 600 | +0.19 (+0.11, +0.27) | 0.77 | weak |
| H8 | Sliding Tackle | Ground defending duel win rate | MD | 585 | +0.37 (+0.29, +0.44) | 0.68 | supported |
| H8 | Sliding Tackle | Ground defending duel win rate | FW | 311 | +0.25 (+0.14, +0.35) | 0.46 | noise-limited |
| H9 | Heading Accuracy | Air duel win rate | DF | 587 | +0.52 (+0.46, +0.58) | 0.76 | supported |
| H9 | Heading Accuracy | Air duel win rate | MD | 528 | +0.52 (+0.46, +0.58) | 0.87 | supported |
| H9 | Heading Accuracy | Air duel win rate | FW | 305 | +0.43 (+0.33, +0.52) | 0.83 | supported |
| H10 | Jumping | Air duel win rate | DF | 587 | +0.18 (+0.09, +0.26) | 0.76 | weak |
| H10 | Jumping | Air duel win rate | MD | 528 | +0.33 (+0.25, +0.41) | 0.87 | supported |
| H10 | Jumping | Air duel win rate | FW | 305 | +0.14 (+0.03, +0.25) | 0.83 | weak |
| H11 | Aggression | Fouls per 90 minutes | DF | 601 | +0.03 (-0.05, +0.11) | 0.81 | no evidence |
| H11 | Aggression | Fouls per 90 minutes | MD | 586 | +0.36 (+0.28, +0.43) | 0.88 | supported |
| H11 | Aggression | Fouls per 90 minutes | FW | 319 | +0.28 (+0.18, +0.38) | 0.90 | supported |

Full tables, sensitivity analyses, negative controls and all 11 per-attribute figures are in [docs/RESULTS.md](docs/RESULTS.md) and `results/`.

## Method

1. **Pre-registered rules:** All hypotheses, thresholds, noise-ceiling rules, multiple-testing corrections and checks were fixed in [docs/PROTOCOL.md](docs/PROTOCOL.md) before any attribute values were joined to match metrics.
2. **Difficulty-adjusted metrics ([docs/METRICS.md](docs/METRICS.md)):**
   - **xG model:** 5-fold match-grouped logistic regression on 42,499 non-penalty shots (distance, angle, distance squared, header, free-kick, header x distance; AUC 0.775).
   - **xP model:** 5-fold match-grouped histogram gradient boosting on 1,565,356 passes (coordinates, length, forward progression, angle, pass type, unknown-end handling; AUC 0.862).
   - Duels and fouls use per-opportunity win rates and per-90 rates with minimum opportunity thresholds.
3. **Player linking ([DATA_SOURCES.md](DATA_SOURCES.md)):** Name and birth-date matching links 1,506 of 1,513 eligible outfield players with 900+ league minutes (99.5%).
4. **Noise ceilings:** Odd-vs-even match splits with Spearman-Brown adjustment quantify how much rank variance each metric can support in a single season.
5. **Checks:** Launch-snapshot comparison (September 2017), 600/1,500-minute thresholds, exact birth-date matching, team-centred correlations, leave-one-league-out model refits, secondary OLS regression with league and minute controls, three negative controls and a within-group shuffled placebo.

## Limitations

- **One season only:** Data covers the 2017/18 club season only; no claim is made about changes across years. World Cup 2018 and Euro 2016 were not run because tournaments have too few matches per player (`docs/PROTOCOL.md` section 10).
- **Physical attributes out of scope:** Event data has no player tracking, so pace, acceleration, strength, stamina and agility cannot be evaluated.
- **Ratings measure ability, not match output:** A weak or null correlation is a finding about how well match metrics and game ratings track each other, not proof that an attribute is wrong.
- **Event-tag noise:** Wyscout events are coded by trained analysts with quality control, but the dataset paper reports no measured error rate.
- **Range restriction and sub-roles:** Top-five-league players cluster tightly on core positional attributes (e.g., defender tackling SD is roughly a quarter of all outfield players), and broad position groups mix sub-roles (e.g., full-backs vs centre-backs), as reflected in the negative controls.
- **Matching losses:** Seven eligible players dropped from the May 2018 SoFIFA snapshot were excluded rather than back-filled.
- **League offsets are confounded:** Exploratory rating gaps across leagues reflect real differences in player quality, opponent strength and playing style as well as any rating conventions.

## Reproducibility and local explorer

- **Python:** Tested on Python 3.12.10 with pinned dependencies in [pyproject.toml](pyproject.toml).
- **Install:** `pip install -e ".[dev,app]"`
- **Run tests and lint:** `pytest` and `ruff check .`
- **Reproduce all tables and figures from raw data:** `python scripts/run_all.py` (requires raw datasets placed in `data/raw/` as described in [DATA_SOURCES.md](DATA_SOURCES.md))
- **Local player explorer (localhost only):** `streamlit run app/streamlit_app.py` (pick a matched player and inspect their FIFA 18 attribute vs 2017/18 match metric percentiles)

## Documentation

- [DATA_SOURCES.md](DATA_SOURCES.md) — raw dataset provenance, licences, verification counts and matching rules
- [docs/RELATED_WORK.md](docs/RELATED_WORK.md) — literature review and study positioning
- [docs/METRICS.md](docs/METRICS.md) — minute counting, xG/xP models, season rates and noise ceilings
- [docs/PROTOCOL.md](docs/PROTOCOL.md) — pre-registered hypotheses and statistical rules
- [docs/RESULTS.md](docs/RESULTS.md) — complete results, checks and exploratory league offsets

## Data credits and licences

- **Code and documentation:** [MIT License](LICENSE).
- **Wyscout soccer match event dataset (CC BY 4.0, metadata CC0):** Pappalardo, L., Cintia, P., Rossi, A., Massucco, E., Ferragina, P., Pedreschi, D. and Giannotti, F. (2019). A public data set of spatio-temporal match events in soccer competitions. *Scientific Data*, 6, 236. https://doi.org/10.1038/s41597-019-0247-7
- **FIFA 18 player attributes:** Stefano Leone, *FIFA 23 complete player dataset* (Kaggle, listed CC0: Public Domain; originally collected from sofifa.com). No raw or processed copy of the player rating data is stored or redistributed in this repository.
