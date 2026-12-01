# Beyond the Current State: Does Symptom History Improve Prediction of Frequent Nocturnal Awakenings in Midlife Women?

*Development and internal validation of prediction models in the Study of Women's Health Across the Nation (SWAN)*

**Paola Aguirre Ruelas**

Study completed November 2026.

**Manuscript status:** Draft for review. Public redistribution of this manuscript is not authorised. No licence is granted for the manuscript. Not peer reviewed. Not externally replicated.

## Background

Individuals with similar observed health states may have reached them through different longitudinal histories. Cohort studies and clinical follow-up frequently collect repeated symptom measurements, yet the incremental predictive value of earlier observations beyond contemporary measurements cannot be assumed. The measured present may already capture relevant historical information, or earlier observations may contain predictive information unavailable from a single assessment. Repeated-measure prediction methods provide several ways to represent that information [1].

Frequent nocturnal awakenings in midlife women provide a suitable model system because of their prevalence, heterogeneous longitudinal patterns and repeated measurement within the Study of Women's Health Across the Nation (SWAN) [2, 3].

Although previous studies have characterised longitudinal sleep trajectories and identified predictors of subsequent sleep disturbances, the incremental predictive contribution of earlier symptom measurements beyond a prespecified contemporary-state model remains insufficiently characterised.

## Objective

To estimate whether, and by how much, adding two prespecified summaries of earlier symptom measurements improves probabilistic prediction of frequent nocturnal awakenings (three or more nights per week) at the next observed adjacent visit, relative to a prespecified contemporary-state model. The primary analysis included women below the symptom threshold at the prediction visit and with at least one earlier admissible observation. Recurrences were included. The primary predictive contrast was evaluated once in participants not used for model development.

## Methods

**Design and data.** We conducted a longitudinal prediction study with internal validation, using public-use SWAN data from baseline and visits 1–10 (version-specific citations in Data Sources). The unit of analysis was a pair of adjacent numbered visits (t, t+1); skipped visits were not bridged, and women could contribute several pairs. Women were assigned to participant-disjoint development and evaluation partitions (approximately 70/30) by a deterministic function of their identifier. M1 and M2 used identical rows within each partition.

**Outcome and eligibility.** Frequent nocturnal awakenings were defined as reporting waking several times a night on three or more nights per week over the previous two weeks (levels 4 or 5 of a five-level item). The primary endpoint was this state at visit t+1 among women below the threshold at t. Pairs required valid, dated answers at both visits, an outcome questionnaire completed more than 14 days after the prediction index, and at least one earlier admissible answer. The prediction index was the latest known completion day of the questionnaire, interview or physical measurements at visit t, with a known questionnaire day required. Earlier symptom answers required a known questionnaire day before that of visit t. Predictors with unknown dates or dates later than the index were treated as missing when eligible for imputation. The horizon varied between pairs.

**Models.** Two unpenalised additive logistic regressions with prespecified terms, no variable selection, tuning or interactions were fitted to the same development pairs:

- M1: current awakening level (indicators), trouble falling asleep, early awakening, hot flashes, night sweats, CES-D score (including its restless-sleep item) [4], age (restricted cubic spline) [5], body mass index, past-month use of hormone therapy and birth-control pills, and years since baseline.
- M2: M1 plus the most recent earlier admissible awakening level and the proportion of earlier admissible answers at level 4 or 5.

For the primary endpoint the models contained 13 and 15 parameters, respectively, excluding intercepts. Menopausal stage, FSH and estradiol were in neither model.

**Missing data.** Missing covariates were completed using multiple imputation by chained equations [6, 7], with 20 chains and 10 sweeps, predictive mean matching (five donors) for continuous and ordinal covariates and Bayesian logistic draws for medication variables. A single 20-sweep rerun was permitted if convergence criteria were not met [8]. The imputation procedure was learned on development data and applied without refitting to evaluation rows. Outcomes and history terms were excluded from imputation models; the plan recorded as a hypothesis that this could favour M2. The direction and magnitude of any resulting bias remain unknown. Predicted probabilities were averaged across the 20 fitted models before scoring.

**Estimand and inference.** The primary estimand was the pair-weighted Brier score difference [9, 10], M2 − M1, in the evaluation partition. Negative values favour M2. The 95% percentile interval was estimated using 10,000 paired participant-cluster bootstrap resamples [11], with fitted models and predictions held fixed. Superiority was declared if its upper limit was below zero. This is a criterion of superiority to zero, not a clinical threshold. The prespecified reference of 0.002 was descriptive only; no minimum improvement was required for superiority. A second prespecified seed was used; conflicting decisions would have rendered the result inconclusive. This was the sole confirmatory contrast. A descriptive full-procedure bootstrap (500 replicates) resampled development and evaluation participants and repeated model development and prediction. Sensitivity analyses, secondary endpoints and secondary performance measures were exploratory; their intervals were unadjusted for multiplicity. Discrimination and calibration were assessed using standard prediction-model measures [12, 13, 14].

**Prespecification.** The primary endpoint, partition, models, estimand and decision rule were fixed in dated local records before model fitting. The plan was not publicly registered. Descriptive evaluation-partition counts were known during planning. Two reporting and release amendments were drafted after development results were available and adopted before evaluation; neither changed the primary analysis. Predictive performance in the evaluation partition was computed once. Supplementary Methods describe the full specification and implementation departures.

![Study design](figures/editorial/figure1_design.png)

*Figure 1. Prediction task, participant-disjoint development and evaluation, and paired bootstrap. Counts are rounded to the nearest five.*

## Results

### Adding history improved prediction

Models were developed in approximately 1,795 women (8,980 visit pairs; 1,695 events) and evaluated once in approximately 795 other women (4,015 pairs; 765 events, 19.1%). Counts are rounded to the nearest five. Adding two summaries of earlier answers to one questionnaire item reduced the Brier score from 0.144 to 0.134: a difference of **−0.0095 (95% CI −0.0129 to −0.0062)**, a relative reduction of 6.6%. The primary interval is conditional on the fitted models. The prespecified superiority criterion was met, and the second bootstrap seed did not change the decision. A descriptive bootstrap that repeated the entire model-development procedure yielded an interval of −0.0126 to −0.0062; none of 500 replicates failed.

### Greater risk differentiation with broadly preserved calibration

From the 5th to the 95th percentile of its predictions, M1 ranged from 0.07 to 0.41 and M2 from 0.06 to 0.54. At the 95th percentile, the estimated observed proportions from the flexible calibration curves were 0.38 (pointwise 95% band 0.34 to 0.42) for M1 and 0.50 (0.45 to 0.54) for M2. Point estimates suggested some overprediction at the upper end, although the corresponding predicted probabilities lay within the pointwise bands. These percentiles are model-specific and do not necessarily represent the same observations.

**Table 1. Exploratory predictive performance.**

| Measure | M1 (95% CI) | M2 (95% CI) | M2 − M1 (95% CI) |
|---|---|---|---|
| AUROC | 0.681 (0.658–0.704) | 0.742 (0.720–0.765) | 0.061 (0.045–0.078) |
| Log-loss | Not reported | Not reported | −0.0276 (−0.0369 to −0.0190) |
| Calibration intercept | −0.05 (−0.15 to 0.05) | −0.03 (−0.13 to 0.05) | Not tested |
| Calibration slope | 0.90 (0.78–1.02) | 0.94 (0.85–1.04) | Not tested |
| Observed/expected | 0.96 (0.89–1.04) | 0.98 (0.92–1.04) | Not tested |

*Intervals are unadjusted for multiplicity. The calibration intervals include their respective ideal values; this is not evidence of calibration equivalence.*

![Calibration curves](figures/editorial/figure3_calibration.png)

*Figure 2. Flexible calibration curves for the primary endpoint (exploratory), with pointwise 95% bands.*

### Predictive improvement across the examined analytical specifications

Across the six reported sensitivity analyses, all intervals remained below zero. The five pair-based analyses yielded differences between −0.0092 and −0.0096, numerically close to the primary estimate despite changes in eligibility, history representation, covariate specification, observation weighting and missing-data handling.

**Table 2. Exploratory sensitivity analyses.**

| Analysis | Brier M1 → M2 | Difference (95% CI) | Relative change |
|---|---|---|---|
| S1 Strict prediction index | 0.144 → 0.134 | −0.0095 (−0.0129 to −0.0062) | −6.6% |
| S6 Alternative history terms | 0.144 → 0.135 | −0.0094 (−0.0126 to −0.0062) | −6.5% |
| S7 Observation weights | 0.144 → 0.134 | −0.0096 (−0.0133 to −0.0062) | −6.7% |
| S8 Complete cases | 0.142 → 0.133 | −0.0092 (−0.0126 to −0.0058) | −6.5% |
| S9 Equal woman weighting | 0.194 → 0.168 | −0.0261 (−0.0340 to −0.0186) | −13.5% |
| S10 Race/ethnicity adjustment | 0.144 → 0.134 | −0.0094 (−0.0128 to −0.0061) | −6.6% |

*S1 and the primary result agree at the released precision. Six of eight prespecified sensitivity analyses are reported; S5 (questionnaire mode) and T1 (hormone use) are withheld. Intervals are exploratory and unadjusted.*

Equal weighting of women rather than visit pairs yielded a 13.5% relative Brier reduction using the same fitted predictions. This is a different estimand, not a second confirmation or a demonstrated larger individual benefit.

### Beyond the primary endpoint: an informative boundary

**Table 3. Exploratory secondary prediction tasks.**

| Endpoint | Brier M1 → M2 | Difference (95% CI) | Relative change |
|---|---|---|---|
| All eligible pairs | 0.168 → 0.154 | −0.0142 (−0.0171 to −0.0112) | −8.4% |
| Persistence | 0.216 → 0.193 | −0.0231 (−0.0295 to −0.0169) | −10.7% |
| First observed onset | 0.100 → 0.099 | −0.0007 (−0.0021 to +0.0006) | −0.7% |

*Each endpoint has its own population and fitted models. Differences between endpoints were not tested.*

Predictive improvement was observed for all eligible visit pairs and for persistence of frequent nocturnal awakenings. For first observed onset, however, the incremental contrast was inconclusive. By definition, eligible women had no earlier admissible report above the symptom threshold. The historical frequency term was constant at zero and omitted; the most recent historical symptom level was restricted to three below-threshold categories. Whether the inconclusive finding reflects restricted historical information, differences in the prediction task or statistical precision remains unresolved.

![Forest plot](figures/editorial/figure2_forest.png)

*Figure 3. Paired Brier differences across the primary and exploratory analyses. Only the primary contrast is confirmatory.*

## Discussion

### Principal findings

Among midlife women reporting nocturnal awakenings below the frequency threshold, two summaries of previous symptom measurements improved next-visit probabilistic prediction beyond a prespecified contemporary-state model. The relative Brier reduction was 6.6% in participants not used for model development, with numerically similar estimates across the five reported pair-based sensitivity analyses.

Exploratory analyses indicated greater differentiation of predicted risk, accompanied by improved discrimination and broadly preserved calibration. No Brier decomposition or formal comparison of calibration was performed. These findings support incremental predictive value relative to the evaluated model, rather than the development of a more complex predictive architecture.

### Relationship to previous research

In SWAN, Kravitz et al. identified heterogeneous longitudinal patterns of frequent nocturnal awakenings and associations between premenopausal symptom trajectories and subsequent awakenings [2]. Matthews et al. characterised joint longitudinal patterns of sleep maintenance problems, vasomotor symptoms and reproductive hormones [15]. Freeman et al. identified premenopausal sleep disturbance as a predictor of poor sleep around menopause [16].

Outside menopause-specific cohorts, LeBlanc et al. identified previous insomnia episodes as a risk factor for subsequent insomnia among initially good sleepers [17]. Xu and Ma developed and temporally validated a model predicting future poor sleep quality among older adults with good baseline sleep [18]. Their main text does not describe earlier sleep measurements among predictors or an explicit history-versus-current contrast; the full supplementary candidate list was not verified. These studies address associations with historical sleep disturbances or prospective risk prediction. The present study instead explicitly estimates incremental out-of-sample predictive performance attributable to adding historical symptom measurements to a specified contemporary-state model.

Studies of blood pressure and cardiovascular risk have reported limited or modest incremental improvements from incorporating previous measurements [19, 20, 21]. More detailed temporal representations produced limited additional improvements in suicide-risk prediction relative to models already containing simpler historical predictors [22]. Work on diabetes-related outcomes demonstrates that the contribution of longitudinal information can depend on the particular outcome being predicted [23].

Our findings extend this empirical literature to repeated measurements of a self-reported symptom in midlife women. A targeted, non-exhaustive literature review did not identify a direct precedent combining the specific below-threshold prediction task, explicit history-versus-current comparison and paired participant-disjoint evaluation. Literature access was incomplete; no claim of priority is made.

### What information does symptom history contribute?

| Explanation | Potential source of improvement | Approach to distinguish it |
|---|---|---|
| Stable susceptibility | Earlier symptoms inform persistent between-person differences. | Compare history with stable individual characteristics and long-term burden. |
| Measurement error | Repeated observations compensate for a noisy current measurement. | Repeated contemporary measurements or measurement-error models. |
| Limited current-state model | Historical terms compensate for omitted predictors, nonlinearities or interactions. | Matched comparisons with richer contemporary-state benchmarks. |
| Temporal dependence | Symptom recency or sequence carries additional information. | Compare order-sensitive representations with matched order-independent summaries. |

These explanations are not mutually exclusive and the present design cannot distinguish them. The inconclusive first-observed-onset result does not establish an absence of predictive value, nor determine which historical characteristics explain the gain in the primary population.

### The unit of evaluation matters

Equal weighting of women rather than visit pairs produced a numerically larger relative Brier reduction of 13.5% using the same predictions. Pair-weighted evaluation gives greater influence to participants contributing more eligible observations, whereas woman-weighted evaluation assigns equal influence to each participant. Eligible pair counts depend on observation and symptom status. Related work demonstrates the relevance of informative cluster size to predictive performance assessment [24]. Our results show that the magnitude of the estimated improvement depends on the weighting scheme; they do not establish that women with shorter histories benefit more or that individual predictions are more reliable.

### Strengths

The primary task, models, estimand and decision rule were specified before model fitting. Development and evaluation were participant-disjoint, with a single predictive evaluation. The models were compared on identical observations, uncertainty estimation accounted for repeated observations within women, and preprocessing and imputation were learned exclusively in development. Confirmatory, exploratory and descriptive analyses are distinguished, including the inconclusive first-observed-onset result.

### Limitations

**Validity of the estimated gain.** Exclusion of the outcome and historical predictors from imputation was identified in the plan as a possible source of differential advantage for M2, but its direction and magnitude are unknown. Complete-case analysis changes the population and cannot settle this concern. Missing-data and observation-weighting assumptions cannot be verified. The additive contemporary-state model might omit information a richer representation could capture. CES-D includes a restless-sleep item, resulting in construct overlap rather than temporal leakage; its effect on the contrast was not examined.

**Interpretation of longitudinal information.** A history proportion based on one earlier answer and one based on nine enter the model alike, although their precision differs. Observation spacing, the order beyond the latest response and the histories of other symptoms were not represented. Thus, the study does not distinguish repeated measurement of a construct from the predictive value of its temporal course.

**Scope of prediction.** The outcome was self-reported and dichotomised; intervening symptoms were unobserved, recurrences were included and the prediction horizon varied. Only eligible observed adjacent pairs with prior symptom information were evaluated. Menopausal stage, estradiol and FSH were not predictors. The pooled AUROC combines between-person and within-person comparisons. Average improvement does not establish individual benefit or prediction stability, and clinical utility was not evaluated.

**Generalisability and reporting.** Validation was internal to one SWAN partition; there was no external replication or independent reproduction of empirical results. Descriptive evaluation counts were known during planning, and prespecification relies on dated local records without public registration. Two prespecified sensitivity analyses, subgroup results and the scaled Brier score are not reported. The available results do not support conclusions about heterogeneity across those subgroups. The released code and synthetic demonstration do not reproduce the empirical results from the source files.

### Implications and future research

Longitudinal health prediction should distinguish information in historical observations from information already represented by the contemporary state. Four questions follow: how much improvement remains after richer or error-corrected contemporary measurements; which historical properties contribute, including stable susceptibility, cumulative burden, recency and temporal ordering; whether denser physiological and symptom measurements improve first-episode prediction; and whether historical predictive gains generalise across populations and observation schedules. These require new prespecified investigations with matched predictive comparisons.

## Conclusion

Among midlife women in SWAN who were below the threshold for frequent nocturnal awakenings, adding two summaries of earlier symptom measurements to a prespecified contemporary-state model improved prediction at the next observed adjacent visit. In participants not used for model development, the Brier score decreased from 0.144 to 0.134 (difference −0.0095; 95% CI −0.0129 to −0.0062), a relative reduction of 6.6% that met the prespecified criterion for superiority.

The improvement demonstrates that the historical observations contained predictive information not captured by the evaluated representation of the current state. This finding is conditional on the models and analytical procedures used. A richer representation of contemporary measurements might account for some or all of the improvement, while the influence of the imputation specification remains unresolved.

Predictive improvement does not identify its underlying source. Historical observations may reflect persistent individual susceptibility, compensate for measurement error, provide information omitted from the contemporary-state model or capture temporal dependence. The inconclusive result for first observed onset leaves open whether historical information can improve prediction of a first recorded episode.

The central question emerging from this study is therefore more specific than whether the past matters: **under what conditions does an individual's history add predictive information beyond a strong representation of the present and stable between-person differences?**

Addressing this question requires distinguishing persistent individual differences from within-person change, evaluating richer and error-corrected representations of the contemporary state, and establishing whether historical predictive gains generalise across populations and measurement timescales.

## Research declarations

**Funding:** This research was self-funded and received no external funding.

**Conflicts of interest:** The author declares no competing interests.

**Ethics:** This study involved secondary analysis of existing public-use SWAN datasets. No separate ethics committee review was obtained.

## Author contributions and AI assistance

All participant-level statistical computations were performed locally using Python. No participant-level records, participant identifiers, or individual predictions were transmitted to external AI services.

Generative AI tools were used by the author to assist with code implementation, statistical calculations, documentation formatting, and language editing. The author designed and executed the research, made all analytical decisions, and retains full responsibility for the scientific report, interpretation, and conclusions.
