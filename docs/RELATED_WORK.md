# Related work

Search date: 9 December 2026.

This file records existing work that links EA Sports FIFA (or SoFIFA) player ratings to real football data, and how Rating Check differs from each item. Every item below was read before it was listed. Where only part of a source could be read, that is stated.

## How the search was done

Sources searched: Google Scholar, publisher pages, arXiv, Kaggle, GitHub and general web search.

Queries included: "FIFA ratings real performance", "SoFIFA attributes validity", "FIFA player ratings Wyscout", "video game ratings vs match statistics", "FIFA ratings construct validity", "FIFA attribute ratings vs goals minus xG", "Football Manager attributes validity", and searches for each paper named below.

Inclusion rule: the work must use FIFA / SoFIFA ratings together with some real-world football outcome, or be a review or method paper that directly bears on that link. Items that only analyse FIFA ratings against other FIFA ratings are listed in a short group of their own because they are often cited as if they validated the ratings.

## A. Peer-reviewed or formally published work

### A1. Ratings used to predict match results

**Carpita, M., Ciavolino, E. and Pasca, P. (2019). Exploring and modelling team performances of the Kaggle European Soccer database. *Statistical Modelling*, 19(1), 74-101.**
https://statmod.org/smij/Vol19/Iss1/Carpita/Abstract.html
- What it did: built role-based team indicators (the abstract says from preliminary analysis, expert evaluation and player positions on the pitch), then modelled the probability of a home win with logistic regression (plus Elo and random effects) and compared it with several machine learning models.
- Data: Kaggle European Soccer Database, whose player attributes come from SoFIFA (as noted by Wakelam et al. 2022), 10 European leagues, 2009/10 to 2015/16.
- Finding: the role-based indicators improved match outcome prediction; defensive indicators mattered most in later seasons.
- How Rating Check differs: it uses team-level aggregates to predict a team result. It never asks whether a single attribute matches the player's own matching action.

**Su, J., Wong, D. and Wang, L. (2025). Predicting European top 5 league football match results based on EA series football video game data and betting odds. Proceedings of ICSTPA 2024, ACM, 285-291.** https://doi.org/10.1145/3723936.3723980
Record: https://research.mpu.edu.mo/en/publications/predicting-european-top-5-league-football-match-results-based-on-/
(Only the abstract could be read.)
- What it did: combined EA ratings (7 categories, 34 skills) with bookmaker odds and compared XGBoost, random forest, CNN, LSTM and SVM against an odds-only baseline.
- Data: five seasons of the top five European leagues.
- Finding: all models beat the baseline; random forest reached 55.9% accuracy on match outcome.
- How Rating Check differs: the target is the match result, not individual player actions, and the ratings are used as features, not tested.

**Matano, F., Richardson, L. F., Pospisil, T., Eubanks, C. and Qin, J. (2018). Augmenting Adjusted Plus-Minus in Soccer with FIFA Ratings. arXiv:1810.08032.**
https://arxiv.org/abs/1810.08032
(Preprint; no journal named on the paper.)
- What it did: used each player's FIFA overall rating as the prior mean in a Bayesian adjusted plus-minus model.
- Data: English Premier League play-by-play, 2015/16 to 2017/18; preseason SoFIFA overall ratings.
- Finding: the augmented model had the lowest out-of-sample error; FIFA ratings helped most early in the season.
- How Rating Check differs: it uses only the overall rating and only goal difference as the outcome. The paper states it does not use individual attributes.

### A2. Ratings used to explain market value or wages

**Carpita, M., Pasca, P., Arima, S. and Ciavolino, E. (2023). Clustering of variables methods and measurement models for soccer players' performances. *Annals of Operations Research*.** https://doi.org/10.1007/s10479-023-05185-w
- What it did: grouped 29 SoFIFA attributes with three clustering methods, built higher-order PLS-SEM composites, and compared them with EA's own grouping.
- Data: Leone's Kaggle SoFIFA dataset, 2018/19, top five leagues, 2,662 outfield players.
- Finding: the statistical composites related more strongly to market value and wages than EA's grouping did.
- How Rating Check differs: the external check is money (value and wages), not on-pitch actions. The authors list predictive validity as future work.

**Ezzeddine, M., Pradier, P.-C. and Scelles, N. (2025). Pricing football transfers using video gaming data. *Journal of Sports Analytics*, 11.** https://doi.org/10.1177/22150218251390384
- What it did: hedonic regression of transfer fees and salaries on FIFA ratings, real counting stats and other variables.
- Data: Futhead FIFA ratings, transfers 2007/08 to 2018/19.
- Finding: contract length, skills, online visibility and buying-club activity relate to price.
- How Rating Check differs: ratings are used as predictors of price. The paper notes known limits of the ratings (rater expertise, consistency, update frequency, bias) but does not test them.

### A3. Ratings analysed against themselves

**Barreira, D. and Moreira, V. (2025). From EA Sports FIFA ratings to players' trajectories: longitudinal and positional analysis with vector autoregressive models. *Revista Portuguesa de Ciencias do Desporto (RPCD)*, 2025/3, 28-49.** https://doi.org/10.5628/rpcd.25.03.28
Open copy: https://rpcd.fade.up.pt/_arquivo/artigos_soltos/2025-3/2025-3-02.pdf
- What it did: described attribute distributions and correlations by position and forecast attribute trajectories with VAR models.
- Data: Kaggle European Soccer Database, ratings 2007 to 2016.
- Finding: overall rating related strongly to potential and reactions, weakly to many technical attributes; VAR models were "far from precise prediction tools".
- How Rating Check differs: no real match data is used. The authors note that the values "are not direct performance measurements" and point to "the lack of external validation against independent performance data". That missing external check is what Rating Check provides for one season.

**Feldman, J. (2025). Can We Really Predict Which Football Players Will Succeed? Proceedings of icSPORTS 2025, SciTePress, 38-49.** https://doi.org/10.5220/0013671000003988
Open copy: https://www.scitepress.org/PublishedPapers/2025/136710
- What it did: predicted whether players reach 95% of their FIFA potential using engineered career features, XGBoost and random forest, with SHAP.
- Data: Kaggle European Soccer Database, 2008 to 2016.
- Finding: ROC AUC about 0.79; growth trajectory features mattered more than static ratings.
- How Rating Check differs: both input and outcome are FIFA ratings. The author notes that the outcome "does not necessarily reflect real-world career accomplishments" and says future work "should extend this analysis to alternative datasets that track objective performance metrics".

**Cefis, M. Statistical Methods and Tools for Football Analytics. PhD thesis, University of Brescia (XXXV cycle).**
https://bodai.unibs.it/bdsports/wp-content/uploads/sites/2/2023/04/Tesi-MATTIA-CEFIS.pdf
(The final part of the thesis could not be read.)
- What it did: built role-specific composite performance indicators from SoFIFA attributes with higher-order PLS-SEM, checked them against EA overall rating, market value and wages, and in a later chapter added them to an xG model.
- Data: SoFIFA attributes for the top five leagues (2018/19 and 2021/22); 660 Serie A shots from 2019/20 for the xG chapter.
- How Rating Check differs: the composites are validated against value, wages and the EA overall rating. The xG chapter uses ratings to improve shot prediction rather than testing whether each attribute matches its own real action.

### A4. Reviews and method papers

**Wakelam, E., Steuber, V. and Wakelam, J. (2022). The collection, analysis and exploitation of footballer attributes: A systematic review. *Journal of Sports Analytics*, 8(1), 31-67.** https://doi.org/10.3233/JSA-200554
Open copy: https://uhra.herts.ac.uk/handle/2299/25433
(The last part of the review could not be read.)
- What it did: reviewed 132 papers (1999 to 2020) and catalogued 1,518 player attributes.
- Relevance: lists SoFIFA as a common source, describes its ratings as crowd and scout based, and warns that such data "must be clearly identified as subjective". In the part read, it reports no study that validates game attributes against real event data.

**Pappalardo, L., Cintia, P., Ferragina, P., Massucco, E., Pedreschi, D. and Giannotti, F. (2019). PlayeRank: data-driven performance evaluation and player ranking in soccer via a machine learning approach. *ACM Transactions on Intelligent Systems and Technology*, 10(5), 1-27.** https://doi.org/10.1145/3343172
Open copy: https://arxiv.org/abs/1802.04987
- What it did: rated players per match from Wyscout events using weights learned from match outcomes, and validated the ranking against professional scouts.
- Relevance: same data provider and family of event data as Rating Check, and a model for validating a rating against an outside judgement. It does not use video game ratings.
- How Rating Check differs: the rating under test is the game's, and the check is per attribute rather than one overall score.

## B. Student and informal work (lower evidence, listed for completeness)

**Shin, J. and Gasparyan, R. A novel way to Soccer Match Prediction. Stanford CS229 class project, 2014.**
https://cs229.stanford.edu/proj2014/Jongho%20Shin,%20Robert%20Gasparyan,%20A%20novel%20way%20to%20Soccer%20Match%20Prediction.pdf
- What it did: predicted La Liga match outcomes from FIFA 15 squad ratings and compared with a predictor built on real team match statistics.
- Finding: the ratings-based predictor matched or beat the real-statistics predictor (about 0.80 vs 0.75 hit rate).
- How Rating Check differs: match outcome only; the attributes themselves are not tested.

**Wartin, N. (2026). Evaluating the Predictive Accuracy of FIFA/EAFC 25. *The Lens Journal*, 4(1).**
https://thelensjournal.com/wp-content/uploads/2026/07/6.-Nate-Evaluating-the-Predictive-Accuracy-of-FIFA_EAFC-25.pdf
(Review status not stated.)
- What it did: replayed 30 Premier League matches in the game five times each and compared results.
- Finding: 35.6% accuracy against a 33.3% random baseline; far fewer goals than reality.
- How Rating Check differs: tests the game engine's match results, not player attributes, on a very small sample.

**adhirajms, FIFA-Machine-Learning (GitHub).**
https://github.com/adhirajms/FIFA-Machine-Learning
- What it did: fuzzy-matched RotoWire real statistics to Leone's FIFA 16 to 22 data for the top five leagues and trained models to predict FIFA ratings from real statistics.
- How Rating Check differs: this is the closest public project in data terms, but it runs in the other direction (real stats predict the rating), uses raw counting stats, and reports no results in the README. It does not adjust for action difficulty, estimate noise, or test pre-stated attribute-metric pairs.

**FIFPlay (2026). How Accurate Are FC 27 Player Ratings Compared to Real Life?**
https://www.fifplay.com/fc-27-player-ratings-vs-real-life-stats/
- What it did: an explainer that maps each face stat to real statistics and their gaps. It runs no test and states there is no verified accuracy figure for the ratings.

## C. Checked and not included

- Coates and Parshakov (2022), crowd-sourced Transfermarkt values: the readable summary did not confirm how FIFA ratings were used, so it is left out until the paper can be read.
- Fan articles comparing FIFA's highest-rated forwards with real top scorers: none could be located with a clear author and method, so none are cited.
- Football Manager "ratings vs reality" articles: no data or method given.
- Course projects that analyse FIFA attributes against wages or overall rating only, with no real match data.
- Kicker journalist ratings vs xG (krusi1/football-ratings): about newspaper ratings, not game ratings.

## What the search shows

Across the items found, FIFA / SoFIFA ratings have been used in three ways: as features to predict match results, as features to explain market value, and as data to be described or forecast on their own. In every case read, the ratings are an input or the outcome. None of the items read takes a single attribute, pairs it with the real action it describes, and checks whether players rated higher at it actually do it better in matches. Several authors name this external check as a gap (Barreira and Moreira 2025; Feldman 2025; Carpita et al. 2023; Wakelam et al. 2022). This search does not prove that no such study exists, especially in non-English or unpublished work.

## Chosen differences

These were chosen after the search above, to separate Rating Check from every item listed.

1. **Attribute-level, construct-matched pairs.** Each attribute is tested only against the real action it names (for example Finishing against finishing over expected, Standing Tackle against ground defending duel win rate). Prior work uses the overall rating or bundles of attributes, and targets results, value or wages.
2. **Difficulty-adjusted real metrics.** Finishing and passing are measured against the project's own expected-goals and expected-pass-completion models, so a player is not credited for easy shots or safe passes. The closest public project uses raw counting statistics.
3. **A noise ceiling for every metric.** Split-half reliability (odd vs even matches) sets the highest correlation each metric could show. A weak correlation with a noisy metric is reported as noise-limited, not as evidence against the attribute. None of the items read estimates this.
4. **Rules fixed and committed before any result.** Pairs, expected signs, eligibility, effect measure, multiple-testing correction, negative controls and a shuffled-player placebo are written into `docs/PROTOCOL.md` and committed before any attribute is compared with any metric. Every pair is reported, including failures.
5. **Leave-one-league-out replication.** Every result is rebuilt on four leagues and checked on the fifth, in turn.
6. **Two snapshots with different meanings.** The end-of-season ratings test whether ratings reflect the season; the launch ratings test whether they anticipated it. The two are reported separately.

Rating Check does not test physical attributes (pace, strength, stamina), because event data has no tracking, and it makes no claim about seasons other than 2017/18.
