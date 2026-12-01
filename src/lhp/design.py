"""Prediction index, admissibility, eligibility, history, participant partition, design matrices.
Input: a long frame of CLEANED rows, one per person and visit (schema in DATA_AVAILABILITY.md)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import guards as G
from . import spec as SP


FORM_DATE = {"TRBLSLE": "SAADAY", "WAKEARL": "SAADAY", "HOTFLAS": "SAADAY", "NITESWE": "SAADAY",
             "CESD": "INTDAY", "HT_PM": "INTDAY", "BCP_PM": "INTDAY", "BMI": "PHYDAY", "AGE": "AGEDAY"}


COVARIATES = list(FORM_DATE)


HISTORY_COLS = ["hist_depth", "hist_n_ge4", "hist_prop_ge4", "hist_mean_W", "hist_last_W", "hist_visits_since_last",
                "hist_any_ge4"]


FEATURE_COLS = ["W", *COVARIATES, "YEARS", "T_idx", *HISTORY_COLS]


def _history(visit: np.ndarray, w: np.ndarray, saa: np.ndarray) -> np.ndarray:
    """Per-woman history summaries. Row j uses rows s with visit_s < visit_j, valid W_s,
    SAADAY_s known and SAADAY_s < SAADAY_j. 'Most recent' is by date (ties: later visit)."""
    n = len(visit)
    out = np.full((n, len(HISTORY_COLS)), np.nan)
    for j in range(n):
        if np.isnan(saa[j]):
            continue                       # index undefined: history undefined
        ok = (visit < visit[j]) & ~np.isnan(w) & ~np.isnan(saa) & (saa < saa[j])
        depth = int(ok.sum())
        out[j, 0] = depth
        out[j, 1] = int((w[ok] >= SP.EVENT_CUT).sum())
        out[j, 6] = float(out[j, 1] > 0)
        if depth:
            out[j, 2] = out[j, 1] / depth
            out[j, 3] = w[ok].mean()
            cand = np.flatnonzero(ok)
            last = cand[np.lexsort((visit[cand], saa[cand]))[-1]]
            out[j, 4] = w[last]
            out[j, 5] = visit[j] - visit[last]
    return out


def age_day(d: pd.DataFrame) -> pd.Series:
    """Completion day that dates AGE. Three cases are kept apart:
      interview day known                               -> INTDAY
      interview not completed (no day, no answers)      -> SAADAY   (source: study documentation)
      interview answers present but no interview day    -> unknown  (conservative: AGE becomes 'undated_form')
    A frame without the INT_CONTENT column cannot tell the last two cases apart and is refused."""
    if "INT_CONTENT" not in d.columns:
        raise ValueError("the cleaned frame lacks INT_CONTENT (sap02_clean.extract_analysis_visit): the date of AGE cannot be certified")
    not_done = d["INTDAY"].isna() & ~d["INT_CONTENT"].astype(bool)
    return d["INTDAY"].where(~not_done, d["SAADAY"])


def build_index_frame(long: pd.DataFrame, index_kind: str = SP.INDEX_PRIMARY) -> pd.DataFrame:
    """One row per (person_id, visit) with the index day, admitted predictors and history.
    `long` is the output of sap02_clean.assemble / load_analysis_long."""
    if index_kind not in (SP.INDEX_PRIMARY, SP.INDEX_STRICT):
        raise ValueError(f"unknown index definition: {index_kind}")
    G.require_unique_visits(long, "build_index_frame")
    d = long.sort_values(["person_id", "visit"]).reset_index(drop=True).copy()
    d["AGEDAY"] = age_day(d)
    if index_kind == SP.INDEX_PRIMARY:
        idx = d[["SAADAY", "INTDAY", "PHYDAY"]].max(axis=1, skipna=True)
    else:
        idx = d["SAADAY"].copy()
    d["T_idx"] = idx.where(d["SAADAY"].notna())
    d["index_kind"] = index_kind
    for var, datecol in FORM_DATE.items():
        date = d[datecol]
        has = d[var].notna()
        undated = has & date.isna()
        late = has & date.notna() & d["T_idx"].notna() & (date > d["T_idx"])
        reason = d[f"{var}_reason"].astype(object).copy()
        # v0.2-R1: AGE follows the same rule as every other predictor. It is released as integer years AT ITS FORM DATE;
        # the v0.2 back-shift made the index-time value depend on a later interview day.
        no_index = has & d["T_idx"].isna()            # no dated questionnaire: nothing can be certified
        reason[undated] = "undated_form"
        reason[late] = "form_after_index"
        reason[no_index] = "index_undefined"
        d.loc[undated | late | no_index, var] = np.nan
        d[f"{var}_reason"] = reason
    d["YEARS"] = d["T_idx"] / 365.25
    hist = np.vstack([_history(g["visit"].to_numpy(float), g["W"].to_numpy(float), g["SAADAY"].to_numpy(float))
                      for _, g in d.groupby("person_id", sort=False)])
    for k, c in enumerate(HISTORY_COLS):
        d[c] = hist[:, k]
    # v0.1 depth (visit number only), kept solely to quantify the effect of the chronological rule
    d["hist_depth_v01"] = d.groupby("person_id", sort=False)["W"].transform(lambda s: s.notna().cumsum().shift(fill_value=0))
    return d


def build_pairs(idx_frame: pd.DataFrame) -> pd.DataFrame:
    """Index rows (visits 0-9) with next-visit outcome, horizon and the eligibility decision."""
    G.require_unique_visits(idx_frame, "build_pairs")
    d = idx_frame
    nxt = d[["person_id", "visit", "W", "SAADAY", "mode", "HT_SINCE", "BCP_SINCE"]].copy()
    nxt["visit"] -= 1
    nxt.columns = ["person_id", "visit"] + [f"{c}_next" for c in nxt.columns[2:]]
    p = d[d["visit"] <= 9].merge(nxt, on=["person_id", "visit"], how="left", indicator="_m")
    p["has_next_record"] = (p.pop("_m") == "both")
    p["horizon"] = p["SAADAY_next"] - p["T_idx"]
    c_w, c_wn = p["W"].notna(), p["W_next"].notna()
    c_d, c_dn = p["SAADAY"].notna(), p["SAADAY_next"].notna()
    c_h = p["horizon"] > SP.RECALL_DAYS
    p["pair_v01"] = c_w & c_wn                               # the v0.1 pair definition, for the exclusion flow
    p["at_risk_index"] = c_w & c_d                           # a prediction could be issued here (S7 denominator)
    p["eligible"] = c_w & c_wn & c_d & c_dn & c_h
    reason = np.select(
        [~c_w, ~p["has_next_record"], ~c_wn, ~c_d, ~c_dn, ~c_h],
        ["no valid WAKEUP at t", "no record at visit t+1", "no valid WAKEUP at t+1", "SAADAY_t unknown",
         "SAADAY_t+1 unknown", "recall window overlaps index (horizon <= 14 d)"], default="eligible")
    p["exclusion_reason"] = reason
    p["event"] = np.where(c_wn, (p["W_next"] >= SP.EVENT_CUT).astype(float), np.nan)
    p["sympt_t"] = np.where(c_w, (p["W"] >= SP.EVENT_CUT).astype(float), np.nan)
    return p


def endpoint_mask(p: pd.DataFrame, endpoint: str) -> pd.Series:
    if endpoint == "A":
        return p["W"].notna()
    if endpoint == "B":
        return p["W"] < SP.EVENT_CUT
    if endpoint == "persistence":
        return p["W"] >= SP.EVENT_CUT
    if endpoint == "first_onset":
        return (p["W"] < SP.EVENT_CUT) & (p["hist_any_ge4"] == 0)
    raise ValueError(f"unknown endpoint: {endpoint}")


def analysis_population(p: pd.DataFrame, endpoint: str = SP.PRIMARY_ENDPOINT, min_depth: int = 1) -> pd.DataFrame:
    """Eligible pairs of one endpoint with at least `min_depth` admitted earlier observations."""
    return p[p["eligible"] & endpoint_mask(p, endpoint) & (p["hist_depth"] >= min_depth)].copy()


def _hash_fraction(salt: str, swanid) -> float:
    return int(hashlib.sha256(f"{salt}:{int(swanid)}".encode()).hexdigest()[:12], 16) / 16 ** 12


def participant_split(ids: pd.Series, salt: str = SP.SPLIT_SALT, eval_fraction: float = SP.EVAL_FRACTION) -> pd.Series:
    """Participant-level assignment by salted hash, threshold 0.30.
    A function of person_id only: independent of every data value. IDs are canonicalised
    with int() so a float-typed ID column cannot silently move women between partitions."""
    G.canonical_ids(ids)
    u = ids.map(lambda x: _hash_fraction(salt, x))
    return pd.Series(np.where(u < eval_fraction, "evaluation", "development"), index=ids.index)


def cv_fold(ids: pd.Series, partition: pd.Series, salt: str = SP.CV_SALT, k: int = SP.CV_FOLDS) -> pd.Series:
    """Grouped folds for DEVELOPMENT women only. Evaluation women get NaN and can never
    enter a fold."""
    G.canonical_ids(ids)
    f = ids.map(lambda x: int(hashlib.sha256(f"{salt}:{int(x)}".encode()).hexdigest()[:12], 16) % k).astype(float)
    return f.where(partition == "development")


def rcs_knots(age_observed: pd.Series) -> tuple[float, float, float]:
    """Knots at the 10th, 50th and 90th percentiles of OBSERVED age in the training rows."""
    obs = age_observed.dropna().to_numpy(float)
    if len(obs) < 3:
        raise SP.EstimabilityError("fewer than three observed ages: knots cannot be placed")
    k = np.quantile(obs, [0.10, 0.50, 0.90])
    if not (k[0] < k[1] < k[2]):
        raise SP.EstimabilityError("age knots are not strictly increasing")       # expected in small resamples: typed, counted
    return tuple(float(x) for x in k)


def rcs3(x: np.ndarray, knots: tuple[float, float, float]) -> np.ndarray:
    """Restricted cubic spline, 3 knots: returns the single non-linear basis column."""
    k1, k2, k3 = knots
    pos = lambda z: np.clip(z, 0, None) ** 3
    return (pos(x - k1) - pos(x - k2) * (k3 - k1) / (k3 - k2) + pos(x - k3) * (k2 - k1) / (k3 - k2)) / (k3 - k1) ** 2


def design_matrix(rows: pd.DataFrame, model: str, endpoint: str, knots: tuple[float, float, float],
                  race: bool = False, history_terms: list[str] | None = None) -> tuple[np.ndarray, list[str]]:
    """Design matrix (no intercept column) for M1 or M2 with the prespecified terms.
    M2 = M1 + history terms, on the same rows. Raises on any missing value and on any
    term outside the allow-list (stage, released status, outcome, future items)."""
    if model not in ("M1", "M2"):
        raise ValueError("model must be 'M1' or 'M2'")
    hist = list(SP.HISTORY_TERMS[endpoint] if history_terms is None else history_terms) if model == "M2" else []
    allowed_hist = set(SP.HISTORY_TERMS[endpoint]) | set(SP.HISTORY_TERMS_S6)
    for t in hist:
        if t not in allowed_hist or any(s in t.lower() for s in SP.FORBIDDEN_SUBSTRINGS) or t in SP.RETIRED:
            raise ValueError(f"term not allowed in a design matrix: {t}")
    cols, names = [], []
    for lev in SP.W_LEVELS[endpoint]:
        cols.append((rows["W"] == lev).to_numpy(float)); names.append(f"W{lev}")
    for v in SP.SYMPTOM_LINEAR + ["CESD"]:
        cols.append(rows[v].to_numpy(float)); names.append(v)
    age = rows["AGE"].to_numpy(float)
    cols += [age, rcs3(age, knots)]; names += ["AGE", "AGE_rcs"]
    for v in ("BMI", "HT_PM", "BCP_PM", "YEARS"):
        cols.append(rows[v].to_numpy(float)); names.append(v)
    if race:
        for code in sorted(SP.RACE_LABELS):
            if code != SP.RACE_REFERENCE:
                cols.append((rows["race_baseline"] == code).to_numpy(float)); names.append(f"race{code}")
        if rows["race_baseline"].isna().any():
            raise ValueError("race sensitivity: rows with unknown race must be excluded, not imputed")
    for t in hist:
        cols.append(rows[t].to_numpy(float)); names.append(t)
    X = np.column_stack(cols)
    if np.isnan(X).any():
        bad = [n for n, c in zip(names, X.T) if np.isnan(c).any()]
        raise ValueError(f"missing values in design matrix columns {bad}: impute or exclude first")
    return X, names


def future_invariance_check(long: pd.DataFrame, cuts=range(0, 10), seed: int = 20261118,
                            builder=None) -> pd.DataFrame:
    """Scramble every row with visit > c (values permuted across rows, 30% of rows dropped),
    rebuild, and count index-time cells at visits <= c that changed. Covers cleaning output,
    date-based admissibility, chronological history and the index day. It does NOT certify
    the provenance of a released value inside row t, imputation, or model fitting."""
    builder = builder or build_index_frame
    rng = np.random.default_rng(seed)
    cols = [c for c in FEATURE_COLS]
    base = builder(long).set_index(["person_id", "visit"])[cols]
    value_cols = [c for c in long.columns if c not in ("person_id", "visit", "race_baseline", "_source")]
    out = []
    for c in cuts:
        pert = long.copy()
        idx = pert.index[pert["visit"] > c]
        for col in value_cols:
            pert.loc[idx, col] = rng.permutation(pert.loc[idx, col].to_numpy())
        drop = rng.choice(idx, size=int(0.3 * len(idx)), replace=False) if len(idx) else []
        f = builder(pert.drop(index=drop)).set_index(["person_id", "visit"])[cols]
        b = base[base.index.get_level_values("visit") <= c]
        q = f.reindex(b.index)
        changed = ~((b == q) | (b.isna() & q.isna()))
        out.append({"cut_visit": c, "rows_checked": len(b), "cells_checked": int(changed.size),
                    "cells_changed": int(changed.to_numpy().sum()),
                    "features_with_changes": ";".join(changed.columns[changed.any()].tolist())})
    return pd.DataFrame(out)
