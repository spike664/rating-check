# Data sources

Neither dataset is stored in this repository. Both are downloaded by hand into `data/raw/`, which is git-ignored. This file records where each one comes from, its licence, the exact files used, and what was checked on load.

## 1. Wyscout public soccer match event dataset (real matches)

**Citation (required by the licence).** Pappalardo, L., Cintia, P., Rossi, A., Massucco, E., Ferragina, P., Pedreschi, D. and Giannotti, F. (2019). A public data set of spatio-temporal match events in soccer competitions. *Scientific Data*, 6, 236. https://doi.org/10.1038/s41597-019-0247-7

**Licence.** CC BY 4.0, with metadata under CC0, as stated in the paper. The individual figshare records leave their licence field empty, so the paper's statement is the one relied on here.

**Source.** Figshare collection https://figshare.com/collections/Soccer_match_event_dataset/4415000. Files were downloaded on 9 December 2026 and checked against the MD5 values figshare publishes:

| File | Figshare file id | MD5 |
|---|---|---|
| events.zip | 14464685 | 7c20e8647e7eda58d7838a0c7b1ec6ab |
| matches.zip | 14464622 | 51d80beb17480919f69a53a0152c2d71 |
| players.json | 15073721 | f28ddf6326281efeda6488b2169f5609 |
| teams.json | 15073697 | 1381ff9449f21105090729cf0e086b5b |
| competitions.json | 15073685 | 3dc210a4805dda5337b0ff9f7eaa407a |
| eventid2name.csv | 21385245 | 46daf16100ece0c743eedc9adcfea162 |
| tags2name.csv | 21385239 | e7acb14918d00e40c80a898b1da8fc39 |

Place them in `data/raw/wyscout/` and unzip `events.zip` into `events/` and `matches.zip` into `matches/`.

**Counts on load** (from `ratingcheck.wyscout`):

| Competition | Season | Matches | Events | Players with events |
|---|---|---:|---:|---:|
| England | 2017/18 | 380 | 643,150 | 514 |
| France | 2017/18 | 380 | 632,807 | 541 |
| Germany | 2017/18 | 306 | 519,407 | 473 |
| Italy | 2017/18 | 380 | 647,372 | 533 |
| Spain | 2017/18 | 380 | 628,659 | 557 |
| European Championship | 2016 | 51 | 78,140 | 452 |
| World Cup | 2018 | 64 | 101,759 | 602 |
| **Total** | | **1,941** | **3,251,294** | |

The match and event totals equal those reported in the paper. All five club leagues have only regular-time matches; the two tournaments include extra time and penalty shootouts.

**Checks and known issues**
- Every event and match record has the fields the loaders rely on (checked on load; the loader stops if one is missing).
- Every match lists exactly 22 starters.
- `players.json` lists 3,603 players, while the paper reports 4,299. Lineups and benches reference 3,618 distinct player ids, so 15 ids have no entry in `players.json`. Every player id that appears in an event has an entry.
- Some events carry player id 0 (for example about 48,000 in England). These are stoppages and other non-player events and are excluded from player metrics.
- The paper describes quality control (operators per team, a supervisor, automatic cross-checks and manual review of sample matches) but reports no measured error rate for event tags.

## 2. Leone's FIFA player dataset (game ratings)

**Source.** Stefano Leone, "FIFA 23 complete player dataset", Kaggle. https://www.kaggle.com/datasets/stefanoleone992/fifa-23-complete-player-dataset. The data was collected from sofifa.com. File used: `male_players.csv` (5.6 GB, 110 columns), placed in `data/raw/leone_fifa23/`.

**Licence.** The Kaggle page shows "CC0: Public Domain". The underlying ratings are EA Sports' and were collected from SoFIFA, so no raw or processed copy of this data is committed or redistributed here. Only code, summary statistics and figures are published.

**Why this release.** The later "EA Sports FC 24 complete player dataset" keeps one update per edition (FIFA 18: 18 September 2017 only), so it cannot give an end-of-season snapshot. The FIFA 23 release keeps every update: 84 for FIFA 18 between 28 August 2017 and 12 September 2018.

**Snapshots used** (fixed in `ratingcheck.leone`):

| Snapshot | Purpose | Update | Date | Players | Missing birth date |
|---|---|---:|---|---:|---:|
| FIFA 18 primary | Do ratings reflect the 2017/18 season? Last update before 31 May 2018 | 72 | 2018-05-28 | 18,039 | 0 |
| FIFA 18 launch | Did ratings anticipate the season? | 2 | 2017-09-18 | 17,928 | 0 |
| FIFA 17 earliest update | Optional Euro 2016 replication | 1 | 2016-08-25 | 17,516 | 0 |

FIFA 18 update 1 (28 August 2017) predates the game's release and is not used. By 18 September 2017 the club season had already started (about four matchweeks), so the launch snapshot is not fully independent of 2017/18 matches.

**Checks and known issues**
- Each snapshot has exactly one row per player (the loader stops on duplicates).
- League names are not reliable for selecting the five leagues. `league_name` values such as "Premier League", "Serie A" and "Bundesliga" are shared by leagues in other countries and by lower divisions with different league ids, so a filter on the name gives inflated counts (for example 1,192 rows labelled "Premier League" in the primary snapshot). League membership is therefore taken from Wyscout, where each player's team and competition are known per match, and the game data is used only for attributes after players are matched.
- SoFIFA ratings are set by EA from scout and fan input. They are an estimate of ability, not a measurement.

## 3. Linking players between the two sources

Wyscout has no SoFIFA ids, so players are linked by birth date and name (`ratingcheck.matching`, run with `scripts/run_matching.py`; bias check in `scripts/match_bias.py`). Names are decoded (many Wyscout names are stored with literal `\uXXXX` escapes), lower-cased and stripped of accents and punctuation.

Rules, applied in order:
1. Same birth date, and the candidate shares a surname token. The candidate with the most shared name tokens wins; ties are left unmatched.
2. Birth date differs by a slip (same year, and only the day or only the month differs, or the two are swapped). Exactly one candidate must share every surname token and the first initial, or share two or more tokens including the first name.
3. Birth year within one. Exactly one candidate must share the first name and every surname token.

Every match from rules 2 and 3, and every rule 1 match resting on a single shared token, was reviewed by hand. One wrong rule 2 match found in review (two different players with overlapping surnames) led to the first-name and initial conditions above.

**Result against the FIFA 18 primary snapshot** (players who started or came on in at least one league match):

| League | Players | Linked | Rate |
|---|---:|---:|---:|
| England | 515 | 510 | 99.0% |
| France | 542 | 526 | 97.0% |
| Germany | 472 | 470 | 99.6% |
| Italy | 534 | 524 | 98.1% |
| Spain | 557 | 545 | 97.8% |
| **All** | **2,570** | **2,525** | **98.2%** |

Rule 1 linked 2,453, rule 2 linked 54 and rule 3 linked 18. No SoFIFA id is used twice. Birth dates differ between the sources for 72 linked players.

**Bias check.** The 45 unlinked players played a median of 90 league minutes, against 1,388 for linked players, with a similar age and position mix. Among outfield players with at least 900 league minutes, 1,506 of 1,513 (99.5%) are linked. The seven who are not all appear in earlier FIFA 18 updates but not in the 28 May 2018 update, because they were dropped from the database before that date (date of their last FIFA 18 update in brackets): Toulalan (22 Jan), Bakambu (22 Jan), Cannavaro (8 Jan), Juan Cala (26 Feb), Joao Pedro (12 Mar), Jonathan Viera (26 Mar) and Thiago Motta (22 May). The protocol uses only the primary snapshot, so they are excluded rather than given an older rating.
