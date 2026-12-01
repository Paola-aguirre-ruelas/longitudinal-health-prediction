# Beyond the Current State: Does Symptom History Improve Prediction of Frequent Nocturnal Awakenings in Midlife Women?

*Development and internal validation of prediction models in the Study of Women's Health Across the Nation (SWAN)*

Paola Aguirre Ruelas · Study completed November 2026

*Independent research project. Not peer reviewed. Not externally replicated.*

**[Read the scientific report (PDF)](report.pdf)**

## Research question and principal finding

Does an individual's symptom history contain predictive information beyond their measured current state?

In midlife women below the threshold for frequent nocturnal awakenings, incorporating two historical symptom summaries reduced out-of-sample Brier loss by 6.6% (ΔBrier −0.0095; 95% CI −0.0129 to −0.0062).

The measured present, as modelled, did not exhaust the predictive information contained in the past. Whether that information reflects persistent individual susceptibility, measurement error, incomplete contemporary-state representations or temporal dynamics remains an open scientific question.

![Paired Brier differences](figures/editorial/figure2_forest.png)

Only the primary contrast is confirmatory; other contrasts are exploratory. First observed onset was inconclusive. S1 and the primary result agree at the released precision.

## Study design

SWAN baseline through visit 10; approximately 1,795 development women (8,980 visit pairs) and 795 evaluation women (4,015 pairs). Counts rounded to the nearest five. The primary task predicts frequent nocturnal awakenings at the next observed adjacent visit among women currently below the threshold, with at least one earlier admissible answer. Recurrences are included; the horizon is variable and exceeds 14 days.

M1 uses current measurements; M2 adds the latest earlier awakening level and the proportion of previous reports above the threshold. Both are prespecified additive logistic models, evaluated on identical rows in participants not used for development. The primary estimand is the pair-weighted Brier difference with participant-cluster bootstrap uncertainty.

![Design](figures/editorial/figure1_design.png)

## Predictive performance

| Measure | M1 | M2 | Difference (95% CI) |
|---|---:|---:|---|
| Brier score (confirmatory) | 0.144 | 0.134 | −0.0095 (−0.0129 to −0.0062) |
| AUROC (exploratory) | 0.681 | 0.742 | 0.061 (0.045–0.078) |
| Calibration slope (exploratory) | 0.90 | 0.94 | Not tested |

![Calibration](figures/editorial/figure3_calibration.png)

Exploratory predictions spanned a wider probability range with history. Equal weighting of women rather than pairs yielded a relative reduction of 13.5%, under a different estimand. First observed onset was inconclusive; endpoint populations and models differ. Neither individual benefit, a biological mechanism nor clinical utility was established.

## Scientific context

The project complements SWAN trajectory research [2, 15] and previous work on the incremental predictive value of repeated measurements [19, 1]. It examines a specific historical representation relative to a specified current-state model, not the intrinsic value of history. Internal validation, incomplete reporting of prespecified sensitivity and subgroup analyses, and uncertainty about the mechanisms limit interpretation. No priority claim is made.

## Reproducibility

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python demo/run_demo.py
python -m unittest discover -s tests -v
```

The demonstration uses artificial data only. The repository provides analytical methods and selected aggregate results; it cannot reproduce the empirical SWAN results from the original source files.

- [Supplementary methods](METHODS.md)
- [Scientific references](REFERENCES.md)
- [SWAN data citations](DATA_SOURCES.md)
- [Data availability and code provenance](DATA_AVAILABILITY.md)

## Author contributions and AI assistance

All participant-level statistical computations were performed locally using Python. No participant-level records, participant identifiers, or individual predictions were transmitted to external AI services.

Generative AI tools were used by the author to assist with code implementation, statistical calculations, documentation formatting, and language editing. The author designed and executed the research, made all analytical decisions, and retains full responsibility for the scientific report, interpretation, and conclusions.

## Licence

The original code is licensed under the MIT License. This licence does not cover SWAN data, third-party materials, the scientific report, empirical results or figures.
