# Beyond the Current State: The Predictive Value of Longitudinal Symptom History in Midlife Women

**Paola Aguirre Ruelas | Independent Biomedical Research**

December 2026



## Background and objective

Individuals with similar observed health states may have different longitudinal histories and underlying susceptibility to future symptoms. Understanding the predictive value of these histories is relevant to the development of personalised health models.

This study investigates whether historical symptom measurements improve probabilistic prediction beyond contemporaneous information, using nocturnal awakenings in midlife women as a model system.

## Methods

We conducted a longitudinal prediction study using baseline and ten follow-up visits from the Study of Women's Health Across the Nation (SWAN).

The primary endpoint was frequent nocturnal awakenings at the next adjacent numbered visit among women currently below the threshold of three nights per week. Recurrences were included, and at least one earlier admissible symptom measurement was required.

Two prespecified additive logistic regression models were compared:

- **M1:** contemporaneous sleep symptoms, vasomotor symptoms, depressive symptoms, age, BMI, medication use and time since study baseline.
- **M2:** M1 supplemented with the latest admissible historical awakening severity and the proportion of earlier observations with frequent awakenings.

Development and evaluation partitions were participant-disjoint. Multiple imputation was fitted exclusively on development data, and predictions were averaged across 20 fitted models.

The primary estimand was the pair-weighted difference in Brier scores (M2 − M1). Confidence intervals were estimated using 10,000 paired participant-cluster bootstrap replicates, conditional on the fitted models.

The primary specification was frozen before model fitting, with one subsequent predictive evaluation.

## Results

The primary evaluation included approximately 795 women and 4,015 eligible visit pairs.

| Metric | M1 | M2 |
|---|---:|---:|
| Brier score | 0.144 | 0.134 |
| AUROC (exploratory) | 0.681 | 0.742 |
| Calibration slope (exploratory) | 0.90 | 0.94 |

Historical information reduced the Brier score by 6.6%, with an absolute difference of −0.0095 (95% CI: −0.0129 to −0.0062), satisfying the prespecified superiority criterion.

A descriptive full-procedure bootstrap, incorporating model-development variability, produced a similar interval (−0.0126 to −0.0062).

Exploratory AUROC increased by 0.061 (95% CI: 0.045 to 0.078), and log-loss decreased by 0.0276.

### Sensitivity analyses and secondary endpoints

| Analysis | ΔBrier | 95% CI |
|---|---:|---|
| Primary | −0.0095 | −0.0129 to −0.0062 |
| Strict prediction index | −0.0095 | −0.0129 to −0.0062 |
| Alternative history representation | −0.0094 | −0.0126 to −0.0062 |
| Observation weighting | −0.0096 | −0.0133 to −0.0062 |
| Complete cases | −0.0092 | −0.0126 to −0.0058 |
| Woman weighting | −0.0261 | −0.0340 to −0.0186 |
| Additional demographic predictors | −0.0094 | −0.0128 to −0.0061 |
| All eligible pairs | −0.0142 | −0.0171 to −0.0112 |
| Persistence | −0.0231 | −0.0295 to −0.0169 |
| First observed onset | −0.0007 | −0.0021 to +0.0006 |

All analyses other than the primary contrast are exploratory.

The improvement persisted under several alternative specifications. Equal weighting by woman yielded a larger numerical improvement under a different estimand. First observed onset remained inconclusive. Differences between secondary endpoints were not formally tested.

## Scientific interpretation

Historical symptom summaries provided incremental predictive value relative to the specified contemporary benchmark.

This improvement could reflect stable individual susceptibility, repeated measurement of an incompletely observed state, limitations of the contemporary model or temporal symptom dependence. These explanations are not mutually exclusive and cannot be distinguished by the present design.

The findings demonstrate predictive value, not causal biological mechanisms or the independent contribution of temporal ordering.

## Originality

Previous studies have characterised longitudinal sleep disturbances, symptom recurrence and joint hormonal and symptom trajectories in midlife women.

Our targeted literature review identified no direct precedent combining the specific below-threshold prediction task, explicit history-versus-current-information comparison and paired participant-disjoint evaluation. Incomplete literature access prevents a definitive priority claim.

The contribution is primarily empirical: quantifying the incremental predictive value of historical symptom information and characterising its limits.

## Limitations

The study is restricted to internal evaluation within SWAN, self-reported symptoms, observed eligible follow-up and a specified contemporary model. Menopausal stage, estradiol and FSH were not included.

Missing-data assumptions remain unverifiable. Clinical utility, external generalisability and the contribution of temporal ordering were not established.

Prespecified subgroup results and two sensitivity analyses are currently withheld. The scaled Brier score was computed but excluded under disclosure restrictions.

## Future research

The next scientific objective is to determine which properties of longitudinal health information improve individual predictions.

This includes testing stronger contemporary comparators, separating cumulative burden from temporal dynamics, evaluating higher-resolution physiological measurements and investigating transportability across independent populations.

## Conclusion

This study demonstrates that longitudinal symptom history provides incremental prognostic information beyond a prespecified contemporary-state model of frequent nocturnal awakenings in midlife women. In participant-disjoint evaluation, incorporating two historical symptom summaries reduced the Brier score by 0.0095 (95% CI −0.0129 to −0.0062), corresponding to a relative reduction of 6.6%.

The findings identify a limitation of prediction based exclusively on the measured contemporary state under the evaluated model specification. Historical measurements improved probabilistic prediction without requiring additional biomarkers or a more complex model architecture.

However, predictive improvement does not identify its underlying mechanism. Historical observations may capture persistent individual susceptibility, compensate for measurement error, address model misspecification or encode temporal dependence. The inconclusive result for first observed onset further limits interpretation of the predictive contribution of history across distinct symptom transitions.

These findings motivate a central question for longitudinal predictive medicine: under what measurement and modelling conditions does individual history provide prognostic information beyond contemporary assessments and stable individual characteristics?

Resolving this question requires distinguishing persistent between-person heterogeneity from within-person temporal dynamics, evaluating richer representations of the contemporary state, and establishing whether historical predictive gains generalise across populations and measurement timescales.

## Research transparency

The primary analysis was prespecified using dated local records. Public registration has not been established. 

All participant-level statistical computations were performed locally using Python by the author. No participant-level records, participant identifiers, or individual predictions were transmitted to external AI services.

Generative AI tools were used under the author's supervision to assist with code review, drafting technical documentation, and language editing. The author directed the research, made all analytical decisions, and retains full responsibility for the interpretation and conclusions.

External replication and human peer review have not been completed.

---

## Figures and methodological clarifications



![Design](figures/figure1_design.png)

**Figure 1.** Experimental design. Counts are rounded to the nearest 5.

![Forest plot](figures/figure2_forest.png)

**Figure 2.** Difference in Brier score with 95% interval. Only the first row is confirmatory; the other rows are exploratory. S1 and the primary result agree at the released precision.

![Calibration](figures/figure3_calibration.png)

**Figure 3.** Flexible calibration curves of the primary endpoint (exploratory).

## Reading notes

1. **Counts.** "Approximately 795 women and 4,015 pairs" are counts rounded to the nearest 5.
2. **Names used in the report.** Strict prediction index is S1; alternative history representation S6; observation weighting S7; complete cases S8; woman weighting S9; "Additional demographic predictors" is S10 and should read **race/ethnicity adjustment** (the same indicators in both models; no other demographic variable was added).
3. **S1 and the primary analysis.** The estimates and limits agree at the released precision.
4. **Several sensitivity analyses, not all.** The plan has eight. Six are shown; S5 (questionnaire mode) and T1 (reported hormone use) are withheld, with the subgroup results.
5. **Log-loss.** The report gives the difference; the released 95% interval is −0.0369 to −0.0190.
6. **Superiority criterion** means superiority to zero (upper limit of the 95% interval below zero). It is not a clinical threshold, and no claim of a minimum size was prespecified.
7. **Status of each analysis.** The sentence "All analyses other than the primary contrast are exploratory" is too broad. *Confirmatory:* the primary contrast with its fixed-prediction interval, and nothing else. *Descriptive:* the full-procedure bootstrap interval (which is not a second confirmation), the observation-weight summaries (Table 8) and the withheld subgroup results. *Exploratory:* sensitivity analyses, secondary endpoints, discrimination, calibration and log-loss.
8. **The task.** The outcome belongs to the next observed adjacent numbered visit. Recurrences are included, so this is not first-ever onset and a woman can contribute several pairs. Historical eligibility: at least one earlier admissible answer to the awakening item, with a known questionnaire day before that of visit t. The horizon varies between pairs and always exceeds 14 days; no fixed interval is predicted.
9. **Persistence under other specifications.** S7 and S9 change the weighting, S8 selects complete cases and S1 can change eligibility. Agreement among them is not replication.
10. **Imputation.** That excluding the outcome and the history terms from imputation favours M2 is a hypothesis of the plan. Its effect on the observed contrast is unknown.
11. **What the contrast measures.** Incremental performance under two specified models, not the intrinsic informational value of longitudinal history. Further limits (pooled discrimination, unequal precision of historical proportions, individual benefit, the sleep item of CES-D): [LIMITATIONS.md](LIMITATIONS.md).
