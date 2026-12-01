# Supplementary Methods


Specification of the study design and analytical methods. It holds no results. References in square brackets are in [REFERENCES.md](REFERENCES.md).


## Design and data source

This was a longitudinal prediction study with participant-disjoint development and evaluation partitions and a single prespecified evaluation. We used public-use files of the Study of Women's Health Across the Nation (SWAN), baseline and follow-up visits 1 to 10 (ICPSR studies 28762, 29221, 29401, 29701, 30142, 30501, 31181, 31901, 32122, 32721 and 32961), linked by participant identifier. Data were processed on one local machine. Dataset versions and citation details are provided in DATA_SOURCES.md. The analysis plan was not publicly registered.

The unit of analysis was a pair of adjacent numbered visits (t, t+1), with t from 0 to 9. A skipped visit was never bridged. A woman could contribute several pairs.

## Question, prespecification and amendments

The primary question was whether longitudinal individual sleep-symptom history improves the prediction of next-visit frequent nocturnal awakenings beyond a strong current-state benchmark. The statistical analysis plan was fixed before any predictive model was fitted to SWAN data. The primary plan was approved on 24 November and fixed on 26 November 2026. 

Two amendments were adopted on 29 November 2026, before the evaluation. A1 set reporting rules for the secondary measures (when a resample counts as degenerate, when an interval is withheld, ordinary log-loss without clipping). A2 separated the computation of results from their preparation for release. Neither changed the question, the endpoint, the partition, the models, the primary estimand, its interval or its decision rule. Their texts were prepared on 27 November 2026, after the development run, and state that no development result prompted them.

Descriptive counts of the evaluation partition (women, pairs, events, missingness, strata) had been tabulated during planning . No prediction had been computed on that partition before the single evaluation.

## Prediction index and eligibility

For each visit t, the index T was the latest known completion day among Self-Administered Questionnaire A, the interview and the physical measures. T was defined only when the questionnaire day was known. A predictor value was used only if the completion day of its form was known and not later than T; otherwise it was set to missing and imputed. Age was used as released, in completed years, when its form date was known and not later than T, and was never shifted or interpolated. Baseline completion days equal to −1, −7, −8 or −9 were read as days and not as missing codes; the plan states that this reading is not verified for every value and bounds its effect.

A pair was eligible when (1) the awakening item was valid at t; (2) it was valid at t+1; (3) and (4) the questionnaire days at t and at t+1 were known; and (5) the questionnaire at t+1 was completed more than 14 days after T, so that the recall window of the outcome item began after the index. Information of visit t+1 was never a predictor.

History depth was the number of earlier visits with a valid awakening answer on a questionnaire with a known day before the questionnaire day of visit t. Every analysis of predictive performance required a depth of at least 1.

## Outcome and endpoints

The outcome came from the item "Did you wake up several times a night?" over the past two weeks (`WAKEUP`; 1, not in the past two weeks; 2, less than once a week; 3, 1 or 2 times a week; 4, 3 or 4 times a week; 5, 5 or more times a week). The printed wording of levels 1 to 3 has not been confirmed for citation. Frequent nocturnal awakenings were defined as a level of 4 or 5 at t+1.

| Endpoint | Population | Role |
| --- | --- | --- |
| B | Eligible pairs with a level below 4 at t (recurrences included) | Sole primary |
| A | All eligible pairs | Secondary, exploratory |
| Persistence | Eligible pairs with a level of 4 or 5 at t | Secondary, exploratory |
| First observed onset | Endpoint B pairs with no earlier admitted level of 4 or 5 | Secondary, exploratory |

Endpoint B is a transition, not first-ever onset. "First observed" refers to the SWAN record, not to the woman's life. The prediction horizon is the time from the index to the next adjacent numbered visit: it varies between pairs, always exceeds 14 days, and is not a fixed interval.

## Partition

Women were assigned by a deterministic function of the identifier: the first 12 hexadecimal digits of the SHA-256 of a fixed text (salt) joined to the identifier, divided by 16^12. The original partition salt is not distributed. Women with a value below 0.30 formed the evaluation partition (approximately 70/30). No woman was in both partitions. Everything learned (age knots, imputation chain, model coefficients, observation model) came from development rows only.

## Predictors and models

Both models were unpenalised logistic regressions with prespecified terms, estimated by maximum likelihood, without variable selection, tuning or interactions.

**M1 (current state).** Level of the awakening item at t (indicators); trouble falling asleep, early awakening, hot flashes and night sweats at t (linear, 1 to 5); CES-D score (linear); age (restricted cubic spline, three knots at the 10th, 50th and 90th percentiles of the training rows); body mass index (linear); past-month use of hormone therapy and of birth-control pills; and years since baseline at the index (linear).

**M2 (current state and history).** M1 plus two history terms: the most recent earlier admitted level of the awakening item, and the share of earlier admitted answers at level 4 or 5. In first observed onset the share is zero by definition and was dropped, which leaves one history term.

For endpoint B, M1 had 13 parameters and M2 15 (intercept excluded). M1 and M2 were trained on identical development rows and evaluated on identical evaluation rows. Each secondary endpoint had its own pair of models, learned on its own development rows. Menopausal stage (released or reconstructed), FSH and estradiol were not predictors. Race/ethnicity was not a predictor in the primary models.

Hormone therapy meant reported past-month use of at least one of four agents asked at every follow-up visit (estrogen pills; estrogen by injection or patch; combination estrogen/progestin; progestin pills); baseline used its own three items. "No" required an explicit "no" for every expected agent; anything unresolved was unknown and imputed. Other prescription hormones, asked from visit 8, were not read. The CES-D score included its restless-sleep item (`RESTLES`), required at least 16 of 20 valid items and was prorated to 20.

A fit that did not converge, or whose linear predictor exceeded 30 in absolute value, was to be declared failed and could not produce predictions.

## Missing data

Missing covariates were completed by multiple imputation by chained equations (20 chains, 10 sweeps), with predictive mean matching (5 donors) for symptoms, CES-D, age and body mass index, and Bayesian logistic draws for the two medication variables. Each imputation model held the other targets, the current awakening level and years since baseline. The outcome, anything from visit t+1, the history terms, race/ethnicity and other visits of the same woman were excluded. The chain was fitted on training rows only, frozen, and applied without refitting to evaluation rows, each from its own index-time values. Model k was fitted on completed set k; a new row was scored with the 20 models, and the 20 predicted probabilities were averaged before the Brier score was computed. The awakening item, years since baseline, history terms and the outcome were never imputed.

Convergence was judged by the Gelman–Rubin statistic over the second half of the sweeps (limit 1.1) and by convergence of the logistic imputation models. A deficient run was repeated once with 20 sweeps; a second deficiency would have failed the procedure.

## Development

Nine procedures were learned in one run on 26 November 2026: primary, S1, S6, S8, S10, the S7 observation model, and the three secondary endpoints. All were usable and none failed. The permitted imputation rerun (20 sweeps) was used by S1, by endpoint A and by one cross-validation fold; each then met the criterion, and the primary procedure met it at 10 sweeps. Five-fold cross-validation grouped by woman, inside development, was used as a diagnostic of the specification. The primary fitted procedures were not refitted for the held-out evaluation.

## Primary estimand and inference (confirmatory)

The primary estimand was ΔBrier = Brier(M2) − Brier(M1), the pair-weighted mean paired difference in squared error over the eligible evaluation pairs of endpoint B with depth of at least 1. Negative values favour M2. It is conditional on the fitted procedures and on an observed and eligible next-visit questionnaire.

The 95% interval came from a paired cluster bootstrap with predictions fixed: evaluation women were drawn with replacement, each with all her pairs, 10,000 times (seed 2026111802), and the 2.5th and 97.5th percentiles were taken. The bootstrap was repeated with a second prespecified seed (2026111804); if the two runs had led to different decisions, the result would have been declared inconclusive.

The decision rule used the interval only. An upper limit below zero allowed the statement that adding history improved the Brier score; a lower limit above zero, that it worsened it; otherwise the result was inconclusive, which is neither evidence of no improvement nor of equivalence. A reference of 0.002 was descriptive only: it was not a clinical threshold or a success criterion, and it supported no statement of equivalence or of an improvement of at least that size. There was one primary endpoint, one contrast and one confirmatory interval; no adjustment for multiplicity was made.

## Descriptive uncertainty of the whole procedure

A second bootstrap (500 replicates, seed 2026111803) drew development women and evaluation women and repeated every learned step in each replicate (knots, re-seeded imputation chain, both fits, predictions). It was prespecified as descriptive, with limited precision in the tails, and did not replace the primary interval. The interval was to be withheld if more than 5% of the replicates failed.

## Exploratory and descriptive analyses

None of the following supports a confirmatory statement. Sensitivity analyses, secondary endpoints and secondary measures are exploratory; subgroup tables and observation-weight summaries are descriptive, as is the full-procedure interval above. All intervals are 95% percentile intervals from the cluster bootstrap by woman, unadjusted for multiplicity.

| Analysis | Definition | Resamples |
| --- | --- | --- |
| S1 | Index strictly at the questionnaire day; later-dated values, age included, imputed; horizon and time in study measured from that day; procedure relearned in development | 10,000 |
| S6 | History terms replaced by the mean earlier level and the visits since the last admitted answer; relearned | 10,000 |
| S7 | Evaluation pairs weighted by the inverse probability of observation; primary predictions fixed | 2,000 |
| S8 | Complete cases in development and evaluation; relearned without imputation | 10,000 |
| S9 | Each woman weighted equally; primary predictions fixed | 10,000 |
| S10 | Race/ethnicity adjustment (four indicators, largest group as reference) in both models; relearned | 10,000 |
| S5, T1 | Primary predictions within questionnaire-mode strata (with a further row requiring a standard or unrecorded mode also at t+1) and reported hormone-use strata; strata that use t+1 information describe observed subsets | 2,000 |
| Secondary endpoints | ΔBrier for A, persistence and first observed onset, each with its own models | 10,000 |
| Subgroups (descriptive) | ΔBrier, Brier scores and calibration by race/ethnicity and age; ΔBrier by history depth within time in study. Groups with fewer than 20 events, 20 non-events or 30 women were not estimable. No test of equality | 2,000 |

For S7, the observation indicator was modelled by logistic regression on the M2 terms in development at-risk rows; weights were the marginal development proportion divided by the predicted probability, truncated at the 1st and 99th percentiles of the development weights. Weights were held fixed in the resamples.

Secondary measures for the primary endpoint were the C-statistic of each model and its difference (pooled pairs, ties one half), the log-loss difference (no clipping), the calibration intercept (logit of the prediction as offset), the calibration slope, the observed/expected ratio, the scaled Brier score, and a flexible calibration curve (logistic regression on the logit of the prediction with a three-knot restricted cubic spline, knots and grid fixed from the full evaluation sample, pointwise bands at the 5th to 95th percentiles of the predictions in steps of five). Intervals used 2,000 resamples. Under A1, an interval was withheld if more than 1% of its resamples were degenerate for that quantity.

## Execution of the evaluation

The held-out predictive evaluation was conducted once, after the primary analysis was fixed. Subsequent descriptions of released values do not constitute new confirmatory analyses.

## Departures and clarifications to be reported

1. **Helper functions.** The plan listed secondary measures that the frozen library did not implement. They were coded in a separate module. Defects found by independent audit in the frozen helpers were handled outside the frozen code: the observed/expected ratio and the calibration intercept (the primary endpoint and subgroup tables) come from corrective implementations, with the frozen code unchanged. The calibration slope uses the frozen function. Development diagnostics had used the frozen calibration helper and were not recomputed. All were accepted by the PI before the evaluation.
2. **Numbers of resamples.** The plan did not state them for S1, S6, S8, S9, S10 and the secondary endpoints; the PI fixed them (10,000, first seed) before the evaluation. The same decision fixed the pooled C-statistic, the curve and the further S5 row.
3. **Imputation regularisation.** The frozen code adds a small ridge constant (1e-5) in the imputation models; the plan text read does not state it.
4. **Status line of the plan.** The text of the plan calls itself a candidate that is not frozen; the freeze is recorded in separate signed documents, and the file was not edited.
5. **Quantities not reported.** The scaled Brier score was computed as prespecified and is not reported, because with the Brier score it would reveal protected totals. Also not exported: mean log-loss of each model (state only), counts of boundary predictions, the second-seed limits, the bootstrap standard error, counts of degenerate resamples (state of each interval only), and the replicate vector.

## Disclosure protection

Released counts of evaluation results follow the project's rule: 0 is shown, 1 to 9 appears as `<10`, and larger counts are rounded to the nearest 5. Only selected aggregate outputs are reported; disclosure checks do not prove anonymity.

## Software and roles

Analyses used Python, NumPy, pandas and SciPy. See requirements.txt for dependency versions and README.md for author contributions and AI assistance.

## Deviations between the study and the code in this repository

The code here is extracted from the code that was run, with a short list of edits, plus input safeguards added on 1 December 2026 that were **not** in the code that was run ([DATA_AVAILABILITY.md](DATA_AVAILABILITY.md)). The raw-file ingestion and cleaning layer, the access-control layer, the single-use evaluation runner and the study salts are not included. The code therefore documents and demonstrates the method. **The released repository cannot reproduce the empirical SWAN results from the original source files.**

## Additional methodological limitations

The public files do not establish the operational closing date of a visit or subsequent corrections. Reported hormone therapy covers the harmonised agents, not every possible hormone treatment. CES-D is prorated under the study-specific rule. The effect of imputation convergence values near the threshold was not examined. Observation weighting relies on unverifiable assumptions. The 500-replicate full-procedure bootstrap has limited tail precision. Agreement among exploratory analyses is not independent replication because they share participants and, in some cases, predictions. Calibration is assessed in the source cohort only. The synthetic demonstration contains a stable component by construction and is not evidence for any mechanism. See the manuscript for the remaining scientific limitations.
