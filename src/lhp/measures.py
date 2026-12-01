"""Secondary measures (discrimination, calibration, log-loss) with cluster-bootstrap intervals.
Extracted from the confirmatory runner; body unchanged except the alignment checks of guards.py. The corrective calibration intercept and
observed/expected implementations used in the study are here. See METHODS.md, departures."""
from __future__ import annotations

import warnings

import numpy as np

from . import guards as G

FROZEN_LOGIT_LIMIT = 1e-8              # the limit the frozen calibration function applies before taking the logit
GRID_PERCENTILES = tuple(range(5, 100, 5))
MAX_DEGENERATE_SHARE = 0.01            # SAP Section 12; equal to sap02_spec.MAX_DEGENERATE_RESAMPLE_SHARE (checked below)
ROOT_TOLERANCE = 1e-8
DEGENERATE_WHEN = {
    "log_loss_difference": "either mean log-loss is not finite (a prediction of exactly 0 or 1 contradicted by the outcome)",
    "c_statistic": "the resample holds one outcome class",
    "scaled_brier": "the resample holds one outcome class (the reference has no variance)",
    "oe": "the predictions of the resample sum to zero, or the ratio is outside the finite numeric range",
    "calibration_intercept": "the resample holds one outcome class, or the root of the offset equation is not verified",
    "calibration_slope": "the resample holds one outcome class, or the frozen fitter flags separation or non-convergence",
    "curve": "the resample holds one outcome class, the frozen fitter flags the fit, or a fitted value is not finite",
}
TARGETS = {"c_statistic": "pooled event/non-event pairs over all scored pairs; ties one half; women resampled for the interval",
           "scaled_brier": "reference = event proportion of the scored evaluation rows, recomputed in each resample",
           "log_loss": "ordinary log-loss, no clipping",
           "oe": "sum of outcomes / sum of predictions, predictions not clipped",
           "calibration_intercept": "verified root of the frozen offset score equation",
           "calibration_slope": "frozen calibration function"}


def _check(y, *ps):
    G.require_aligned("outcome and predictions", y=y, **{f"prediction_{k}": p for k, p in enumerate(ps, 1)})
    y = np.asarray(y, float)
    ps = [np.asarray(p, float) for p in ps]
    if y.ndim != 1 or y.size == 0 or not np.isfinite(y).all() or not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("outcomes must be a non-empty vector of 0/1 with no missing value")
    for p in ps:
        if p.shape != y.shape or not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
            raise ValueError("predictions must be finite probabilities, one per outcome")
    return (y, *ps)


def check_ids(ids, n: int) -> np.ndarray:
    """One identifier per pair, none missing, none non-finite, all of one kind (numbers, or text). Whatever the
    column type: in a column of Python objects every element is looked at on its own, because a non-finite number
    hidden there is not seen by a test of the column type (delta audit of R1). Called before any statistic."""
    import math
    import numbers
    ids = np.asarray(ids)
    if ids.ndim != 1 or len(ids) != n:
        raise ValueError("one woman identifier per pair is required")
    if ids.dtype.kind in "iu":
        return ids
    if ids.dtype.kind in "fc":
        if not np.isfinite(ids).all():
            raise ValueError("woman identifiers must not be missing or non-finite")
        return ids
    if ids.dtype.kind in "US":
        return ids
    kinds = set()
    for v in ids.tolist():
        if isinstance(v, bool) or v is None:
            raise ValueError("woman identifiers must not be missing or non-finite")
        if isinstance(v, numbers.Real):
            if not math.isfinite(v):
                raise ValueError("woman identifiers must not be missing or non-finite")
            kinds.add("number")
        elif isinstance(v, str):
            kinds.add("text")
        else:
            raise ValueError("woman identifiers must be numbers or text, and none missing")
    if len(kinds) > 1:
        raise ValueError("woman identifiers must be all numbers or all text")
    return ids


def log_loss(y, p) -> np.ndarray:
    """Ordinary log-loss per pair. Infinite where a prediction of exactly 0 or 1 is contradicted by the outcome."""
    y, p = _check(y, p)
    with np.errstate(divide="ignore"):
        return -np.where(y == 1, np.log(p), np.log1p(-p))


def boundary_counts(y, p) -> dict:
    y, p = _check(y, p)
    edge = (p == 0) | (p == 1)
    return {"boundary_predictions": int(edge.sum()), "contradicted_boundary_predictions": int((edge & (p != y)).sum())}


def c_statistic(y, p) -> float:
    """Mann-Whitney form with midranks. NaN when only one outcome class is present."""
    from scipy.stats import rankdata
    y, p = _check(y, p)
    n1 = int(y.sum())
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = rankdata(p)
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def scaled_brier(y, p) -> float:
    y, p = _check(y, p)
    ybar = y.mean()
    ref = ybar * (1 - ybar)
    return float("nan") if ref == 0 else float(1 - ((p - y) ** 2).mean() / ref)


def _logit(p):
    p = np.clip(np.asarray(p, float), FROZEN_LOGIT_LIMIT, 1 - FROZEN_LOGIT_LIMIT)
    return np.log(p / (1 - p))


def offset_intercept(y, p) -> tuple[float, str]:
    """Root a of sum(expit(a + lp)) = sum(y), lp the frozen offset. Unique when both outcome classes are present.
    Bracketed, then verified against the equation: a value is returned only with the status 'estimable'."""
    from scipy.optimize import brentq
    from scipy.special import expit
    y, p = _check(y, p)
    if y.min() == y.max():
        return float("nan"), "not estimable: one outcome class"
    lp, total = _logit(p), float(y.sum())
    f = lambda a: float(expit(a + lp).sum() - total)
    lo, hi = -1.0, 1.0
    while f(lo) > 0 and lo > -4096:
        lo *= 2
    while f(hi) < 0 and hi < 4096:
        hi *= 2
    if not (f(lo) <= 0 <= f(hi)):
        return float("nan"), "not estimable: the offset equation has no bracketed root"
    try:
        a = float(brentq(f, lo, hi, xtol=1e-13, rtol=1e-14, maxiter=500))
    except (ValueError, RuntimeError):                  # no sign change, or no convergence: reported, never raised
        return float("nan"), "not estimable: the root of the offset equation was not found"
    if not np.isfinite(a) or abs(f(a)) > ROOT_TOLERANCE * max(1.0, len(y)):
        return float("nan"), "not estimable: the root of the offset equation is not verified"
    return a, "estimable"


def calibration_corrected(y, p, E) -> dict:
    """Intercept, slope and O/E with one status each. Slope: the frozen function. Intercept and O/E: external
    corrective implementations of the same quantities (audit Major 5)."""
    y, p = _check(y, p)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        frozen = E.calibration(y, p)
    slope = frozen["slope"]
    slope_status = "estimable" if frozen["status"] == "estimable" and np.isfinite(slope) else (
        frozen["status"] if frozen["status"] != "estimable" else "not estimable: the frozen fitter returned no finite slope")
    a, a_status = offset_intercept(y, p)
    total_p = float(p.sum())
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        oe = float(y.sum() / total_p) if total_p > 0 else float("nan")
    oe_status = ("not estimable: the predictions sum to zero" if not total_p > 0
                 else "estimable" if np.isfinite(oe)
                 else "not estimable: the predictions sum to a positive number so small that observed/expected is outside the finite numeric range")
    return {"intercept": a, "intercept_status": a_status, "slope": float(slope) if slope_status == "estimable" else float("nan"),
            "slope_status": slope_status, "oe": oe if oe_status == "estimable" else float("nan"), "oe_status": oe_status}


def curve_setup(p, D) -> dict:
    """Knots and grid from the FULL sample; reused unchanged in every resample."""
    lp = _logit(p)
    import pandas as pd
    knots = D.rcs_knots(pd.Series(lp))                      # raises the frozen EstimabilityError when knots coincide
    grid_p = np.quantile(np.asarray(p, float), [q / 100 for q in GRID_PERCENTILES])
    return {"knots": knots, "grid_p": grid_p, "grid_lp": _logit(grid_p)}


def curve_fit(y, p, setup: dict, E, D):
    """Observed proportion estimated at the grid, or None when it is not defined (see DEGENERATE_WHEN['curve'])."""
    lp = _logit(p)
    y = np.asarray(y, float)
    if y.min() == y.max():
        return None
    X = np.column_stack([lp, D.rcs3(lp, setup["knots"])])
    f = E.fit_logistic(X, y)
    if f["separation_suspected"]:
        return None
    G = np.column_stack([setup["grid_lp"], D.rcs3(setup["grid_lp"], setup["knots"])])
    fitted = E.predict_logistic(f["beta"], G)
    return fitted if np.isfinite(fitted).all() else None


SCALARS = ("log_loss_difference", "c_statistic_M1", "c_statistic_M2", "c_statistic_difference", "scaled_brier_M1", "scaled_brier_M2",
           "calibration_intercept_M1", "calibration_intercept_M2", "calibration_slope_M1", "calibration_slope_M2", "oe_M1", "oe_M2")


def _values(y, p1, p2, E) -> dict:
    """Every scalar of SCALARS for one sample: a finite number, or NaN where it is not defined in this sample."""
    out = {}
    with np.errstate(invalid="ignore"):
        l1, l2 = float(log_loss(y, p1).mean()), float(log_loss(y, p2).mean())
    out["log_loss_M1"], out["log_loss_M2"] = l1, l2
    out["log_loss_difference"] = l2 - l1 if np.isfinite(l1) and np.isfinite(l2) else float("nan")
    for m, p in (("M1", p1), ("M2", p2)):
        out[f"c_statistic_{m}"] = c_statistic(y, p)
        out[f"scaled_brier_{m}"] = scaled_brier(y, p)
        cal = calibration_corrected(y, p, E)
        out[f"calibration_intercept_{m}"], out[f"calibration_slope_{m}"], out[f"oe_{m}"] = cal["intercept"], cal["slope"], cal["oe"]
        for k in ("intercept", "slope", "oe"):
            out[f"{'oe' if k == 'oe' else 'calibration_' + k}_status_{m}"] = cal[f"{k}_status"]
    out["c_statistic_difference"] = out["c_statistic_M2"] - out["c_statistic_M1"]
    return out


def point_measures(y, p1, p2, E, D, SP) -> dict:
    y, p1, p2 = _check(y, p1, p2)
    v = _values(y, p1, p2, E)
    out = {"pairs": int(len(y)), "events": int(y.sum())}
    for m, p in (("M1", p1), ("M2", p2)):
        out[f"brier_{m}"] = float(((p - y) ** 2).mean())
        edge = boundary_counts(y, p)
        out[f"boundary_predictions_{m}"], out[f"contradicted_boundary_predictions_{m}"] = edge["boundary_predictions"], edge["contradicted_boundary_predictions"]
        out[f"log_loss_status_{m}"] = "finite" if np.isfinite(v[f"log_loss_{m}"]) else (
            "not finite: predictions of exactly 0 or 1 are contradicted by the outcome (ordinary log-loss; nothing is clipped)")
    out.update(v)
    out["log_loss_difference_status"] = "estimable" if np.isfinite(v["log_loss_difference"]) else "not estimable: a mean log-loss is not finite"
    for m in ("M1", "M2"):
        both = np.isfinite(v[f"c_statistic_{m}"])
        out[f"c_statistic_status_{m}"] = "estimable" if both else "not estimable: one outcome class"
        out[f"scaled_brier_status_{m}"] = "estimable" if np.isfinite(v[f"scaled_brier_{m}"]) else "not estimable: the reference has no variance (one outcome class)"
    out["targets"] = dict(TARGETS)
    return out


def secondary_measures(y, p1, p2, ids, E, D, SP, reps: int, seed: int, level: float = 0.95) -> dict:
    """Point values, percentile intervals and the flexible calibration curves with pointwise bands."""
    if MAX_DEGENERATE_SHARE != SP.MAX_DEGENERATE_RESAMPLE_SHARE:
        raise RuntimeError("the degenerate-resample limit differs from the frozen specification")
    G.require_aligned("secondary_measures", y=y, p_M1=p1, p_M2=p2, ids=ids)
    y, p1, p2 = _check(y, p1, p2)
    G.require_one_encoding(ids, "secondary_measures")
    ids = check_ids(ids, len(y))
    point = point_measures(y, p1, p2, E, D, SP)
    curves = {}
    for m, p in (("M1", p1), ("M2", p2)):
        try:
            setup = curve_setup(p, D)
            fit = curve_fit(y, p, setup, E, D)
            curves[m] = {"setup": setup, "point": fit, "status": "estimable" if fit is not None else "not estimable: " + DEGENERATE_WHEN["curve"]}
        except SP.NotEstimable as e:
            curves[m] = {"setup": None, "point": None, "status": f"not estimable: {e}"}
    uniq, inv = np.unique(ids, return_inverse=True)
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in SCALARS}
    degenerate = {k: 0 for k in SCALARS}
    cdraws = {m: [] for m in curves}
    cdeg = {m: 0 for m in curves}
    rows = np.arange(len(y))
    for _ in range(reps):
        c = rng.multinomial(len(uniq), np.full(len(uniq), 1.0 / len(uniq)))
        idx = np.repeat(rows, c[inv])
        yb, p1b, p2b = y[idx], p1[idx], p2[idx]
        b = _values(yb, p1b, p2b, E)
        for k in SCALARS:                                   # degeneracy is decided for each quantity on its own
            if np.isfinite(b[k]):
                draws[k].append(float(b[k]))
            else:
                degenerate[k] += 1
        for m, p_b in (("M1", p1b), ("M2", p2b)):
            if curves[m]["point"] is None:
                continue
            f = curve_fit(yb, p_b, curves[m]["setup"], E, D)
            if f is None:
                cdeg[m] += 1
            else:
                cdraws[m].append(f)
    a = (1 - level) / 2
    out = {"point": point, "intervals": {}, "curves": {}, "reps": reps, "seed": seed, "level": level,
           "method": "percentile, cluster = woman, predictions fixed (SAP 8.2)",
           "interval_rule": "amendment SAP01-v0.2-R2-A1 (in force only through the PI's adoption record): degeneracy is decided per quantity; an interval "
                            "is withheld when more than 1% of the resamples are degenerate for that quantity; otherwise it is taken over the resamples in "
                            "which the quantity is defined; every block says whether its bootstrap was attempted and with how many resamples",
           "degenerate_when": dict(DEGENERATE_WHEN)}
    for k in SCALARS:
        share = degenerate[k] / reps
        has_point = bool(np.isfinite(point[k]))
        ok = has_point and share <= MAX_DEGENERATE_SHARE and len(draws[k]) >= 2
        why = ("estimable" if ok else "interval withheld: the point value is not defined" if not has_point
               else "interval withheld: more than 1% of the resamples are degenerate for this quantity" if share > MAX_DEGENERATE_SHARE
               else "interval withheld: fewer than two resamples in which the quantity is defined")
        out["intervals"][k] = {"estimate": point[k] if has_point else None, "bootstrap": "attempted", "attempted_resamples": reps,
                               "degenerate_resamples": degenerate[k], "degenerate_share": share,
                               "ci_low": float(np.quantile(draws[k], a)) if ok else None, "ci_high": float(np.quantile(draws[k], 1 - a)) if ok else None,
                               "status": why}
    for m, cur in curves.items():
        if cur["point"] is None:                         # no full-sample curve: no resample was attempted; there is no count to give
            out["curves"][m] = {"status": cur["status"], "display": "no curve is shown",
                                "bootstrap": "not attempted: the curve is not defined on the full sample", "attempted_resamples": 0,
                                "degenerate_resamples": None, "degenerate_share": None}
            continue
        share = cdeg[m] / reps
        ok = share <= MAX_DEGENERATE_SHARE and len(cdraws[m]) >= 2
        band = np.quantile(np.vstack(cdraws[m]), [a, 1 - a], axis=0) if ok else None
        out["curves"][m] = {"status": "estimable" if ok else "curve shown; bands withheld: more than 1% of the resamples are degenerate for the curve",
                            "display": "curve with pointwise bands" if ok else "curve without bands", "bootstrap": "attempted", "attempted_resamples": reps,
                            "degenerate_resamples": cdeg[m], "degenerate_share": share,
                            "knots_logit": [float(k) for k in cur["setup"]["knots"]], "grid_percentiles": list(GRID_PERCENTILES),
                            "predicted": [float(v) for v in cur["setup"]["grid_p"]], "observed": [float(v) for v in cur["point"]],
                            "band_low": [float(v) for v in band[0]] if ok else None, "band_high": [float(v) for v in band[1]] if ok else None,
                            "note": "descriptive; knots (10th, 50th, 90th percentiles of logit p) and grid fixed from the full sample; pointwise percentile bands"}
    return out
