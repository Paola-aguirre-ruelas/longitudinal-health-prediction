# Beyond the Current State: The Predictive Value of Longitudinal Symptom History in Midlife Women

Paola Aguirre Ruelas

*Independent research project. Not peer reviewed or externally replicated.*

**[Read the full scientific report (PDF)](report.pdf)**

## Research question

Two people can look the same today and have different pasts. **Does a person's symptom history improve the prediction of their next state, once the current state is known?** The model system is frequent nocturnal awakenings (three or more nights a week) in the Study of Women's Health Across the Nation (SWAN), in women who are *below* that threshold at the time of prediction.

## Key finding

The primary task is the **next observed adjacent visit, recurrences included, with at least one earlier admissible answer**. It is not first-ever onset, and the horizon is not fixed: the interval to the next numbered visit varies and exceeds 14 days.

Evaluation in about 795 women and 4,015 visit pairs:

| | M1 | M2 | Difference (95% interval) | Status |
| --- | ---: | ---: | --- | --- |
| **Brier score** | 0.144 | 0.134 | **−0.0095 (−0.0129 to −0.0062)**, −6.6 % | **Confirmatory.** Superior to zero by the prespecified rule |
| C-statistic | 0.681 | 0.742 | 0.061 (0.045 to 0.078) | Exploratory |
| Calibration slope | 0.90 | 0.94 | not compared | Exploratory |

![Forest plot](figures/figure2_forest.png)

One contrast is confirmatory. The other rows of the figure are exploratory. The full-procedure bootstrap interval in the report is descriptive: it is a second description of uncertainty and not a second confirmation. The strict-index analysis (S1) and the primary result agree at the released precision.

First observed onset was inconclusive, which is not evidence that history does not help. 

## Design in one figure

![Design](figures/figure1_design.png)

- **M1:** current state at visit *t* (13 terms). **M2:** M1 plus two summaries of earlier answers to the same item.
- Questions, models, estimand and decision rule were fixed before any model was fitted to SWAN. Women used for learning and for evaluation are disjoint. The evaluation partition was scored once.
- **Estimand:** Brier(M2) − Brier(M1) per visit pair, with a bootstrap that resamples women.

## Calibration — exploratory analysis

![Calibration](figures/figure3_calibration.png)

## Contribution

An empirical quantity with its limits: **how much** two simple history summaries improved out-of-sample probabilistic prediction beyond one specified current-state model, in an evaluation fixed in advance. Our targeted literature review found no direct precedent combining this below-threshold task, an explicit history-versus-current contrast and paired person-disjoint evaluation. Literature access was incomplete, so **no priority is claimed** ([unresolved precedents](REFERENCES.md#unresolved-precedents)).

## What this does not show

- **The intrinsic informational value of longitudinal history.** The contrast is incremental performance between two specified models. Another current-state model or another history representation could give a different contrast.
- **Benefit or stability for an individual.** An average improvement over visit pairs does not establish either.
- **Why** history helps. Stable susceptibility, repeated measurement of a noisy state, a limited current-state model and temporal dependence are all possible, and this design cannot separate them.
- A trajectory or biological mechanism. Order beyond the latest answer is not used; menopausal stage, estradiol and FSH are in no model.
- Transport beyond SWAN, or clinical usefulness. Validation is internal.
- A complete release. Two of eight sensitivity analyses, the subgroups and the scaled Brier score are withheld.

More: [LIMITATIONS.md](LIMITATIONS.md).

## Run the synthetic demonstration

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python demo/run_demo.py
python -m unittest discover -s tests -v
```

It runs the whole method (index, pairs, partition, imputation, M1 and M2, paired estimand, bootstrap) on **artificial data** in seconds. Its numbers are arbitrary, are written only to `demo/output/`, and are **not SWAN findings**.

**This repository cannot reproduce the SWAN results from the original source files.** Raw-file harmonisation, the study salts, the fitted objects and the empirical runner are not included ([details](DATA_AVAILABILITY.md)).

## Where things are

| | |
| --- | --- |
| [SCIENTIFIC_REPORT.md](SCIENTIFIC_REPORT.md) | Scientific report and figures |
| [METHODS.md](METHODS.md) | Full specification, amendments, implementation departures |
| [LIMITATIONS.md](LIMITATIONS.md) · [REFERENCES.md](REFERENCES.md) | Limits; verified literature and unresolved precedents |
| [DATA_AVAILABILITY.md](DATA_AVAILABILITY.md) | Data availability and reproducibility |
| `src/lhp/` · [CODE_PROVENANCE.md](CODE_PROVENANCE.md) | Method code and its relation to the code that was run |
| `demo/` · `tests/` | Artificial-data demonstration; tests |
| `results/authorised/` · `figures/` | Protected aggregate tables; figures drawn from them only |

## Author Contributions and AI Assistance

All participant-level statistical computations were performed locally using Python by the author. No participant-level records, participant identifiers, or individual predictions were transmitted to external AI services.

Generative AI tools were used under the author's supervision to assist with code review, drafting technical documentation, and language editing. The author directed the research, made all analytical decisions, and retains full responsibility for the interpretation and conclusions.

## Licence

The original code is licensed under the MIT License.
This licence does not cover SWAN data, third-party materials,
the scientific report, empirical results or figures.
