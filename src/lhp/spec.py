"""Prespecified constants and model terms. Values equal the frozen SAP-01 v0.2-R2 specification, except the
two hash salts, which are demonstration values. See CODE_PROVENANCE.md."""
from __future__ import annotations

# no imports


class NotEstimable(RuntimeError):
    """An analysis cannot be estimated as specified. Expected, typed, and reported; never a silent fallback."""

class EstimabilityError(NotEstimable, ValueError):
    """Expected data-driven failure of one learned step (coincident age knots, too few observed values or donors,
    a singular imputation model). Counted as a failed replicate by the full-procedure bootstrap. Also a ValueError,
    so callers that already handled the v0.2 ValueError keep working. Any OTHER exception is a programming defect
    and must propagate."""

class ProcedureFailed(NotEstimable):
    """A learned procedure failed (imputation not converged after the single permitted rerun, imputation model not
    converged, or a predictive fit flagged). It yields no predictions, no cross-validation metric and no inference."""

    def __init__(self, stage: str, reason: str):
        super().__init__(f"{stage}: {reason}")
        self.stage, self.reason = stage, reason

SPLIT_SALT = "demo-split"     # NOT the study salt: withheld pending the disclosure decision

EVAL_FRACTION = 0.30           # hash fraction < 0.30 -> evaluation (approximately 70/30, not exactly)

CV_SALT = "demo-cv"           # NOT the study salt

CV_FOLDS = 5

EVENT_CUT = 4                  # frequent awakening: WAKEUP >= 4

PRIMARY_ENDPOINT = "B"

ENDPOINTS = {
    "B": "transition: WAKEUP_t < 4 -> WAKEUP_{t+1} >= 4, recurrences included (sole primary)",
    "A": "next-visit frequent awakening, all eligible pairs (secondary)",
    "persistence": "WAKEUP_t >= 4 -> WAKEUP_{t+1} >= 4 (secondary)",
    "first_onset": "B pairs with no earlier admitted WAKEUP >= 4: first OBSERVED onset in SWAN (secondary)",
}

INDEX_PRIMARY = "end_of_visit"  # latest KNOWN date among SAADAY_t, INTDAY_t, PHYDAY_t; SAADAY_t must be known

INDEX_STRICT = "strict"         # sensitivity S1: SAADAY_t

RECALL_DAYS = 14                # WAKEUP refers to the past two weeks; eligible only if SAADAY_{t+1} - index > 14

DELTA_REF = 0.002               # descriptive reference only. Not a clinical threshold, not a success criterion.

MICE_M = 20

MICE_ITER = 10

MICE_DONORS = 5

MICE_SEED = 2026111801

MICE_RIDGE = 1e-5

MICE_RHAT_THRESHOLD = 1.1       # above this for any imputed target: rerun once with 2 x MICE_ITER sweeps

MICE_MAX_RERUNS = 1             # the single permitted reattempt; if the diagnostic still fails the procedure FAILS (no predictions)

CI_LEVEL = 0.95

BOOT_REPS = 10_000              # conditional (fixed predictions) cluster bootstrap by woman

BOOT_SEED = 2026111802

BOOT_SEED_REPLICATE = 2026111804  # second run of the primary bootstrap (Monte Carlo guard); distinct from every other seed

SECONDARY_BOOT_REPS = 2_000     # secondary measures, subgroup intervals

FULL_BOOT_REPS = 500            # full-procedure bootstrap (descriptive, secondary)

FULL_BOOT_SEED = 2026111803

MAX_FAILED_REPLICATE_FRACTION = (1, 20)   # the same limit as an exact fraction: withheld iff failed * 20 > replicates (integers only)

SEPARATION_ABS_LINEAR_PREDICTOR = 30.0  # a fitted |linear predictor| above this flags suspected separation

MAX_DEGENERATE_RESAMPLE_SHARE = 0.01

IPCW_TRUNCATION = (0.01, 0.99)  # percentile truncation of stabilised weights

IPCW_POSITIVITY_FLOOR = 0.05    # predicted observation probability below this is flagged

RETIRED = {
    "stage_asof": "reconstructed stage, G1 algorithm - invalid (F01, F02); retired from every analysis",
    "stage_asof_cb": "reconstructed stage, codebook order - invalid (F01, F02); retired from every analysis",
    "STATUS": "released menopausal status - longitudinally revised, provenance unresolved (F05); retired (S2)",
    "LMPDAY": "released last-menstrual-period day - longitudinally revised (F05); retired (S3)",
    "FSH": "assay availability date undocumented (S4 retired)",
    "E2AVE": "assay availability date undocumented (S4 retired)",
    "ht_first_use": "first observed HT use - exposure history incomplete (F11); T2 retired",
}

FORBIDDEN_SUBSTRINGS = ("stage", "status", "lmp", "fsh", "e2ave", "_next", "horizon", "event", "ht_since", "bcp_since",
                        "first_use", "interval")

SYMPTOM_LINEAR = ["TRBLSLE", "WAKEARL", "HOTFLAS", "NITESWE"]

W_LEVELS = {"A": [2, 3, 4, 5], "B": [2, 3], "persistence": [5], "first_onset": [2, 3]}   # reference = lowest level present

HISTORY_TERMS = {"A": ["hist_last_W", "hist_prop_ge4"], "B": ["hist_last_W", "hist_prop_ge4"],
                 "persistence": ["hist_last_W", "hist_prop_ge4"], "first_onset": ["hist_last_W"]}

HISTORY_TERMS_S6 = ["hist_mean_W", "hist_visits_since_last"]

IMPUTE_TARGETS = {"TRBLSLE": "pmm", "WAKEARL": "pmm", "HOTFLAS": "pmm", "NITESWE": "pmm", "CESD": "pmm",
                  "AGE": "pmm", "BMI": "pmm", "HT_PM": "logit", "BCP_PM": "logit"}

IMPUTE_AUX = ["W2", "W3", "W4", "W5", "YEARS"]   # complete by eligibility; never imputed; no history, no outcome

RACE_LABELS = {1: "group 1", 2: "group 2", 3: "group 3", 4: "group 4", 5: "group 5"}   # S10 only; unused in the demonstration
RACE_REFERENCE = 4
