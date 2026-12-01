# Limitations


**C** affects the confirmatory result; **E** affects exploratory results.

## 1. What the contrast can mean

- **It is relative to one current-state model (C, E).** M1 is additive, linear except for age and the current level, with no interactions. A richer M1 might reduce the gain, or not; this was not examined.
- **More measurements, or a trajectory? (C, E)** M1 sees each symptom once. M2 adds earlier measurements of the same item as the outcome. The design cannot separate information about a course from the benefit of measuring one construct repeatedly.
- **Four explanations remain open (C, E):** stable individual susceptibility, measurement error in the current state, limits of M1, and temporal dependence. They are not mutually exclusive.
- **"History" means two summaries of one item (C, E).** Order beyond the latest answer, spacing, and the history of other symptoms are not used.
- **Incremental performance, not intrinsic value (C, E).** The observed contrast estimates the incremental performance of one specified model over another. It does not estimate the intrinsic informational value of longitudinal history.
- **An average is not an individual (C, E).** Aggregate predictive improvement does not establish predictive benefit, or stable predictions, for an individual woman. Neither was assessed.
- **History of unequal precision (C, E).** A proportion from one earlier answer and the same proportion from nine enter M2 alike. They carry different evidential precision, and M2 has no term for the number of answers behind them.
- **Prediction, not cause (C, E).** History can stand in for unmeasured stable factors.

## 2. Population and endpoint

- **Recurrences are included (C).** The primary endpoint is a transition between observed states, not a first-ever onset. The same woman can contribute several transitions.
- **Self-report (C, E).** Awakenings over two weeks, dichotomised; no objective sleep measure. What happens between visits is not observed.
- **Observed follow-up (C, E).** Pairs exist only if the next numbered questionnaire is valid and dated. At least one earlier admissible answer is required. Women without one, and pairs across a skipped visit, are outside the analysis. The weighting analysis (S7) relies on conditions that cannot be verified.
- **Menopausal stage, estradiol and FSH are in no model (C, E).** Nothing here is "beyond menopausal stage" or "beyond hormones".
- **The horizon varies (C, E):** the next adjacent numbered visit, more than 14 days after the index. It is not prediction over a fixed interval.

## 3. First observed onset (E)

The share of earlier answers at level 4 or 5 is zero for every row by definition of this population, so M2 has one history term and the remaining term is restricted to levels below 4. The interval contains zero: inconclusive, neither absence of effect nor equivalence. It tests this representation in this population, and not longitudinal information in general. "First" is first in the SWAN record.

## 4. Weighting and comparisons

- **Pair weighting and woman weighting are different estimands (C, E).** The number of pairs per woman depends on her own tendency to be below threshold. The larger numerical difference under equal weighting (S9) is not a larger benefit.
- **Sizes are not comparable across endpoints (E).** Each has its own population, event proportion and models. No contrast between them was planned or tested.
- **Agreement among exploratory analyses adds no confirmatory evidence (E).** They share women, and several share predictions.

## 5. Missing data

- **The outcome and the history terms are excluded from the imputation model (C, E).** Part of the measured gain could reflect imperfect imputation. The plan offers a direction, in favour of M2, as a **hypothesis**; it is not an established bias. Its effect on the observed contrast, in direction and size, is unknown. Complete cases (S8) are the prespecified check, but S8 also changes the population and cannot settle it.
- Missing at random, given the model terms, cannot be verified (C, E).
- Imputation was accepted under a frozen convergence limit (1.1), with one permitted rerun. The effect of values near the limit was not examined (E).

## 6. Measurement and timing

- **The index is the latest known form date (C).** Public files do not give the operational closing of a visit or later corrections.
- Hormone therapy is four self-reported agents, with wording that varies by visit; "no" does not mean absence of all hormone treatment (C, E).
- **CES-D includes a sleep item (C, E).** The implemented score has an item on restless sleep (`RESTLES`), confirmed in the study documentation of all eleven visits. The depressive-symptom predictor therefore overlaps in construct with current sleep. It is measured at visit t, is subject to the same dating rule as other predictors and enters M1 and M2 identically: this is construct overlap, not temporal leakage. How much it affects the contrast was not examined. CES-D coefficients should not be read as depression apart from sleep.
- CES-D is prorated by a rule of this plan (C, E). A few baseline date codes are read as days; the effect is bounded in the plan (C, E).

## 7. Inference

- **Internal validation, one partition (C, E).** No other cohort, calendar period or clinical setting.
- The primary interval holds fitted models fixed (C). The full-procedure interval has 500 replicates and is descriptive; it is not a second confirmatory result.
- The reference 0.002 is descriptive, not a clinical threshold (C). **Clinical utility was not assessed (C, E).**
- **Pooled discrimination combines between-person and within-person ranking (E).** The C-statistic compares visit pairs of different women and of the same woman. An increase does not show better ranking of one woman's own visits, or of women. Calibration is in the source population only (E).
- **Three kinds of evidence.** Confirmatory: the primary contrast only. Descriptive: the full-procedure interval, the observation-weight summaries and the withheld subgroups. Exploratory: sensitivity analyses, secondary endpoints, discrimination, calibration and log-loss. Intervals other than the confirmatory one are unadjusted for multiplicity.

## 8. Execution, independence and reporting

- **Descriptive counts of the evaluation partition were known during planning (C).** No prediction had been made on it, but it was not unseen in an absolute sense.
- **Development cross-validation results were known before amendments A1 and A2 were drafted (E).** Both state that no development result prompted them and neither touches the primary analysis.
- **Prespecification rests on dated, hashed local records (C).** Public registration has not been established.
- **Incomplete release (E).** Subgroups, S5 (questionnaire mode), T1 (hormone use) and history depth are withheld. Nothing can be said about heterogeneity across them. The scaled Brier score was computed and is not reported.
- Displayed values are rounded, and counts are protected. Where two results agree, as S1 and the primary result do, they agree at the released precision; nothing is stated beyond it (C, E).
- **The released repository cannot reproduce the SWAN results from the original source files (C, E).** The code starts at a cleaned long-format frame. Agreement with the frozen code on artificial data, and agreement of the text with released aggregates, are different checks; neither recomputes SWAN performance.
- **No independent reproduction (C, E).** One machine, one environment. Integrity checks concern records, not scientific validity.
- **The agents that implemented the work also wrote this list**, and it is not an independent assessment.

## 9. Synthetic demonstration

Its data contain a strong stable component by construction. It shows that the code runs. It is neither evidence for nor against any of the explanations in section 1.
