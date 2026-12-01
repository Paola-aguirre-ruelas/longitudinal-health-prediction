"""Learning, scoring, paired estimand, cluster bootstrap, decision rule, observation weights.
Extracted from the frozen library; the access-control layer is removed. See CODE_PROVENANCE.md."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.special import expit, logit

from . import design as D
from . import guards as G
from . import impute as I
from . import spec as SP

NotEstimable = SP.NotEstimable
EstimabilityError = SP.EstimabilityError
ProcedureFailed = SP.ProcedureFailed


def _require_development_women(rows: pd.DataFrame, what: str) -> None:
    if (D.participant_split(rows["person_id"]) != "development").any():
        raise ValueError(f"{what}: rows of evaluation-partition women were supplied; nothing may be learned from them")


def require_analysis_rows(rows: pd.DataFrame, endpoint: str, what: str, history_terms: list[str] | None = None) -> None:
    """A procedure is learned and scored only on its analysis population. Rejects: ineligible observations,
    observations outside the endpoint, rows without admitted history, missing outcome, duplicated row keys and a
    `partition` column that contradicts the participant split. An observed outcome does not make a row admissible."""
    need = ["person_id", "visit", "eligible", "W", "hist_depth", "event"]
    absent = [c for c in need if c not in rows.columns]
    if absent:
        raise ValueError(f"{what}: columns {absent} are required to verify the analysis population")
    if not rows["eligible"].fillna(False).astype(bool).all():
        raise ValueError(f"{what}: ineligible observations were supplied (eligibility is decided by sap02_design.build_pairs)")
    if not D.endpoint_mask(rows, endpoint).fillna(False).astype(bool).all():
        raise ValueError(f"{what}: observations outside endpoint {endpoint} were supplied")
    terms = list(SP.HISTORY_TERMS[endpoint] if history_terms is None else history_terms)
    if rows["hist_depth"].isna().any() or (rows["hist_depth"] < 1).any() or rows[terms].isna().any().any():
        raise ValueError(f"{what}: rows must be eligible pairs with history depth >= 1 and every required history term")
    if rows["event"].isna().any():
        raise ValueError(f"{what}: rows without an observed outcome were supplied")
    key = ["person_id", "visit"] + (["_copy"] if "_copy" in rows.columns else [])     # _copy: bootstrap multiplicities
    if rows.duplicated(key).any():
        raise ValueError(f"{what}: duplicated row keys {key}")
    if "partition" in rows.columns and (rows["partition"] != D.participant_split(rows["person_id"])).any():
        raise ValueError(f"{what}: the partition column contradicts the participant assignment")


def fit_logistic(X: np.ndarray, y: np.ndarray, max_iter: int = 100, tol: float = 1e-9) -> dict:
    """Newton-Raphson maximum likelihood, intercept added. Flags non-convergence and
    numerical separation instead of returning a silent, unstable fit."""
    Xd = np.column_stack([np.ones(len(X)), X])
    b = np.zeros(Xd.shape[1])
    ok = False
    for _ in range(max_iter):
        p = expit(Xd @ b)
        h = (Xd * (p * (1 - p))[:, None]).T @ Xd
        try:
            step = np.linalg.solve(h, Xd.T @ (y - p))
        except np.linalg.LinAlgError:
            break
        b += step
        if not np.isfinite(b).all():
            break
        if np.abs(step).max() < tol:
            ok = True
            break
    lp_max = float(np.abs(Xd @ b).max()) if np.isfinite(b).all() else float("inf")
    return {"beta": b, "converged": ok,
            "separation_suspected": bool(lp_max > SP.SEPARATION_ABS_LINEAR_PREDICTOR or not ok)}


def predict_logistic(beta: np.ndarray, X: np.ndarray) -> np.ndarray:
    return expit(np.column_stack([np.ones(len(X)), X]) @ beta)


def aggregate_probabilities(P: np.ndarray) -> np.ndarray:
    """P has one row per imputation. The procedure's prediction is the mean PROBABILITY
    (not the mean logit, and not a pooled-coefficient prediction)."""
    P = np.asarray(P, float)
    if P.ndim != 2 or not ((P >= 0) & (P <= 1)).all():
        raise ValueError("expected an (m, n) array of probabilities")
    return P.mean(axis=0)


def _failed(base: dict, stage: str, reason: str) -> dict:
    return {**base, "fit_failed": True, "status": "failed", "failure_stage": stage, "failure_reason": reason}


def fit_procedure(train: pd.DataFrame, endpoint: str = SP.PRIMARY_ENDPOINT, race: bool = False,
                  history_terms: list[str] | None = None, m: int = SP.MICE_M, n_iter: int = SP.MICE_ITER,
                  seed: int = SP.MICE_SEED, complete_case: bool = False, rhat_threshold: float = SP.MICE_RHAT_THRESHOLD,
                  enforce_convergence: bool | None = None) -> dict:
    """Everything that is LEARNED, from training rows only: age knots, imputation chain,
    m M1 fits and m M2 fits on identical rows. `train` = analysis_population rows of the
    training women (development, or the training folds in cross-validation).

    Rejected before anything is learned: evaluation women, ineligible rows, rows outside the endpoint, rows without
    admitted history or outcome, duplicated keys (require_analysis_rows).

    Returns a dict with `status`:
      ok       both models fitted on identical rows in every imputation
      failed   `failure_stage` is 'imputation' (diagnostics still deficient after the single permitted rerun, or a
               logistic imputation model did not converge) or 'model_fit' (non-convergence or suspected separation).
               A failed procedure cannot predict: predict_procedure raises ProcedureFailed.
    Expected estimability failures of a learned step raise spec.EstimabilityError.

    Convergence rule and chain configuration. On non-synthetic rows the chain configuration must be the specified
    one (MICE_M chains, MICE_ITER sweeps) and the convergence rule is always enforced. On ARTIFICIAL rows a smaller
    configuration is a software test, not an analysis: the diagnostics are computed and the single rerun is applied,
    but a deficient verdict is recorded (`convergence_enforced` False) instead of failing the procedure, unless
    `enforce_convergence=True` is passed. With the specified configuration the rule is enforced on any data."""
    synthetic = set(train["_source"].unique()) == {"SYNTHETIC"} if "_source" in train.columns else False
    specified = m >= SP.MICE_M and n_iter >= SP.MICE_ITER
    if not synthetic and (not specified or enforce_convergence is False) and not complete_case:
        raise ValueError("non-synthetic rows: the specified chain configuration and the convergence rule are mandatory")
    enforce = (not synthetic or specified) if enforce_convergence is None else bool(enforce_convergence)
    _require_development_women(train, "fit_procedure")
    require_analysis_rows(train, endpoint, "fit_procedure", history_terms)
    learned_from = frozenset(G.canonical_ids(train["person_id"]))      # every woman supplied, complete or not
    if race:
        raise NotImplementedError("S10 support checks are not part of this release")
    if complete_case:
        train = train[train[list(SP.IMPUTE_TARGETS)].notna().all(axis=1)]
    knots = D.rcs_knots(train["AGE"])
    y = train["event"].to_numpy(float)
    imputer, sweeps, rhat_max, diag_runs, verdict = None, None, None, [], {"ok": True, "reasons": []}
    if not complete_case:
        # Convergence rule, fixed in advance and blind to the outcome: if the diagnostics are deficient (R-hat above the
        # threshold, constant chains that disagree, an incomplete chain, a logistic imputation model that did not
        # converge) the chains are rerun ONCE with twice as many sweeps. Nothing else changes. If the rerun is still
        # deficient the procedure FAILS: no model is fitted on its imputations. Every run's diagnostics are kept.
        for sweeps in (n_iter, 2 * n_iter)[:1 + SP.MICE_MAX_RERUNS]:
            imputer = I.FrozenMICE(m=m, n_iter=sweeps, seed=seed).fit(I.imputation_frame(train))
            diag = imputer.diagnostics(rhat_threshold)
            verdict = I.convergence_verdict(diag, require_assessable=not synthetic)
            diag_runs.append({"sweeps": sweeps, "diagnostics": diag, "verdict": verdict})
            rhat_max = verdict["rhat_max"]
            if verdict["ok"]:
                break
    out = {"endpoint": endpoint, "knots": knots, "imputer": imputer, "fits": {"M1": [], "M2": []}, "race": race,
           "history_terms": history_terms, "complete_case": complete_case, "n_train_rows": len(train),
           "train_row_keys": I.row_keys(train), "train_person_ids": learned_from, "imputation_sweeps_used": sweeps, "rhat_max": rhat_max,
           "imputation_diagnostic_runs": diag_runs, "imputation_verdict": verdict, "convergence_enforced": enforce,
           "fit_failed": False, "status": "ok", "failure_stage": None, "failure_reason": None}
    if not verdict["ok"] and enforce:
        return _failed(out, "imputation", "diagnostics deficient after the single permitted rerun: " + "; ".join(verdict["reasons"]))
    fits = out["fits"]
    for k in range(1 if complete_case else m):
        rows = train.copy()
        if imputer is not None:
            comp = imputer.completed(k)
            rows[comp.columns] = comp.to_numpy()
        for model in ("M1", "M2"):
            X, names = D.design_matrix(rows, model, endpoint, knots, race=race, history_terms=history_terms)
            if len(X) != len(y):
                raise ValueError(f"{model}, imputation {k}: {len(X)} design rows for {len(y)} outcome rows; "
                                 "M1 and M2 must be fitted on identical rows")
            f = fit_logistic(X, y)
            f["names"], f["n_rows"] = names, len(X)
            fits[model].append(f)
    flagged = [f"{model}[{k}]" for model, fs in fits.items() for k, f in enumerate(fs) if f["separation_suspected"]]
    if flagged:
        return _failed(out, "model_fit", "non-convergence or suspected separation in " + ", ".join(flagged))
    return out


def _predict(proc: dict, rows: pd.DataFrame) -> pd.DataFrame:
    if proc.get("fit_failed", False):
        raise ProcedureFailed(proc.get("failure_stage") or "model_fit",
                              proc.get("failure_reason") or "the procedure is flagged as failed; it yields no predictions")
    if proc["complete_case"]:
        rows = rows[rows[list(SP.IMPUTE_TARGETS)].notna().all(axis=1)]
        completed = [rows[list(SP.IMPUTE_TARGETS)]]
    else:
        completed = proc["imputer"].transform(I.imputation_frame(rows), I.row_keys(rows))
    P = {"M1": [], "M2": []}
    for k, comp in enumerate(completed):
        r = rows.copy()
        r[comp.columns] = comp.to_numpy()
        for model in ("M1", "M2"):
            X, _ = D.design_matrix(r, model, proc["endpoint"], proc["knots"], race=proc["race"],
                                   history_terms=proc["history_terms"])
            P[model].append(predict_logistic(proc["fits"][model][k]["beta"], X))
    out = rows[["person_id", "visit"]].copy()
    out["p_M1"] = aggregate_probabilities(np.vstack(P["M1"]))
    out["p_M2"] = aggregate_probabilities(np.vstack(P["M2"]))
    out["y"] = rows["event"].to_numpy(float)
    if len(out) != len(rows) or not np.isfinite(out[["p_M1", "p_M2", "y"]].to_numpy()).all():
        raise ValueError("M1 and M2 predictions must exist, finite, for exactly the same rows")
    return out


def predict_procedure(proc: dict, rows: pd.DataFrame) -> pd.DataFrame:
    """Score people the procedure was NOT learned from. Nothing is re-estimated. One output row per input row
    (complete rows only, for a complete-case procedure), with BOTH predictions on identical observations.
    The people may be evaluation women or, in grouped cross-validation, development women of the held-out fold:
    the contract is disjointness from the women supplied to fit_procedure, not membership of a partition.
    Refused: any woman supplied for learning, at any visit; rows outside the procedure's analysis population;
    a failed procedure (ProcedureFailed). It does not test whether a decision was based on these rows before.
    The access-control layer of the study (single-use evaluation session) is not part of this release."""
    require_analysis_rows(rows, proc["endpoint"], "predict_procedure", proc["history_terms"])
    G.require_disjoint(proc["train_person_ids"], rows, "predict_procedure")
    return _predict(proc, rows)


def cross_validate(dev: pd.DataFrame, endpoint: str = SP.PRIMARY_ENDPOINT, **fit_kw) -> pd.DataFrame:
    """Grouped 5-fold cross-validation INSIDE development. Each fold repeats every learned
    step on the other four folds. Refuses any woman of the evaluation partition.

    A fold whose procedure fails (imputation, model fit, or an expected estimability failure) produces NO
    predictions: its rows carry NaN probabilities, fit_failed = True and the reason. Every estimator in this module
    rejects non-finite input, so a cross-validation with a failed fold cannot be scored (cv_scoreable is False)."""
    _require_development_women(dev, "cross-validation")
    fold = D.cv_fold(dev["person_id"], pd.Series("development", index=dev.index))
    out = []
    for k in range(SP.CV_FOLDS):
        held = dev[fold == k]
        try:
            proc = fit_procedure(dev[fold != k], endpoint, **fit_kw)
            if proc["fit_failed"]:
                raise ProcedureFailed(proc["failure_stage"], proc["failure_reason"])
            pred = predict_procedure(proc, held).assign(fold=k, fit_failed=False, failure_reason="")
        except NotEstimable as e:                          # typed, expected: recorded, never scored. Anything else propagates.
            pred = held[["person_id", "visit"]].assign(p_M1=np.nan, p_M2=np.nan, y=held["event"].to_numpy(float), fold=k,
                                                    fit_failed=True, failure_reason=f"{type(e).__name__}: {e}")
        out.append(pred)
    return pd.concat(out, ignore_index=True)


def cv_scoreable(cv: pd.DataFrame) -> bool:
    """True only if every fold produced finite predictions. A cross-validation that is not scoreable has no metric."""
    return bool(not cv["fit_failed"].any() and np.isfinite(cv[["p_M1", "p_M2"]].to_numpy()).all())


def _complete(name: str, a) -> np.ndarray:
    """A numeric vector with no missing or non-finite entry. Nothing is ever dropped silently (v0.2-R1)."""
    x = np.asarray(a, float)
    if x.ndim != 1 or x.size == 0 or not np.isfinite(x).all():
        raise ValueError(f"{name}: empty, non-finite or missing values; a paired comparison needs every loss of every pair")
    return x


def paired_loss_difference(y, p_m1, p_m2) -> np.ndarray | pd.Series:
    """Per-pair Brier loss of M2 minus that of M1, for the SAME pairs. Incomplete input is an error.
    Series must share one unique index in one order. Arrays carry no labels and are matched by position; mixing Series
    and arrays is refused. The result keeps the labels of labelled input, and is an array for unlabelled input."""
    G.require_aligned("paired_loss_difference", y=y, p_M1=p_m1, p_M2=p_m2)
    index = y.index if isinstance(y, pd.Series) else None
    y, p1, p2 = _complete("y", y), _complete("p_M1", p_m1), _complete("p_M2", p_m2)
    if not (len(y) == len(p1) == len(p2)):
        raise ValueError("M1 and M2 predictions must cover identical pairs")
    if not np.isin(y, (0.0, 1.0)).all() or ((p1 < 0) | (p1 > 1) | (p2 < 0) | (p2 > 1)).any():
        raise ValueError("outcomes must be 0/1 and predictions probabilities")
    d = (p2 - y) ** 2 - (p1 - y) ** 2
    return d if index is None else pd.Series(d, index=index)


def _per_woman(diff, ids, weights=None):
    """Per woman: S_i = sum of w * d over her pairs, n_i = sum of w (w = 1 without weights).
    All arguments labelled, with one common index, or all unlabelled and matched by position. Identifiers of one encoding."""
    G.require_one_encoding(ids, "loss differences by woman")
    G.require_aligned("loss differences by woman", diff=diff, ids=ids, **({} if weights is None else {"weights": weights}))
    d, ids = _complete("paired loss differences", diff), np.asarray(ids)
    if ids.ndim != 1 or len(ids) != len(d) or pd.isna(ids).any():
        raise ValueError("one non-missing woman identifier per paired loss difference is required")
    w = np.ones(len(ids)) if weights is None else _complete("weights", weights)
    if len(w) != len(d) or (w < 0).any() or not w.sum() > 0:
        raise ValueError("weights must be non-negative, one per pair, with a positive sum")
    f = pd.DataFrame({"id": ids, "wd": w * d, "w": w}).groupby("id")[["wd", "w"]].sum()
    return f["wd"].to_numpy(float), f["w"].to_numpy(float)


def delta_brier(diff, ids, weighting: str = "pair", weights=None) -> float:
    S, n = _per_woman(diff, ids, weights)
    if weighting == "pair":
        return float(S.sum() / n.sum())
    if weighting == "woman":
        return float((S / n).mean())
    raise ValueError("weighting must be 'pair' or 'woman'")


def cluster_bootstrap(diff, ids, weighting: str = "pair", reps: int = SP.BOOT_REPS, seed: int = SP.BOOT_SEED,
                      level: float = SP.CI_LEVEL, chunk: int = 2000, weights=None) -> dict:
    """Paired cluster bootstrap by woman with FIXED predictions (and fixed weights, if given).
    Each resample draws W women with replacement from the W evaluation women. A woman
    drawn c times contributes all her pairs c times (multiplicities kept, never
    de-duplicated). M1 and M2 share every resample because the loss difference is formed
    per pair first. Percentile interval. Nothing is refitted."""
    S, n = _per_woman(diff, ids, weights)
    w = len(S)
    rng = np.random.default_rng(seed)
    est = []
    for start in range(0, reps, chunk):
        c = rng.multinomial(w, np.full(w, 1.0 / w), size=min(chunk, reps - start)).astype(float)
        est.append((c @ S) / (c @ n) if weighting == "pair" else (c @ (S / n)) / w)
    est = np.concatenate(est)
    a = (1 - level) / 2
    lo, hi = np.quantile(est, [a, 1 - a])
    return {"estimate": delta_brier(diff, ids, weighting, weights), "ci_low": float(lo), "ci_high": float(hi), "level": level,
            "weighting": weighting, "weighted": weights is not None, "reps": reps, "seed": seed, "women": int(w),
            "pairs": int(len(np.asarray(ids))), "boot_se": float(est.std(ddof=1)),
            "method": "percentile, cluster = woman, predictions fixed"}


def classify_delta_brier(estimate: float, ci_low: float, ci_high: float, delta: float = SP.DELTA_REF) -> dict:
    """Decision table for Delta = Brier(M2) - Brier(M1) with a two-sided 95% interval.
    Confirmatory statements use the INTERVAL against ZERO only. delta is a descriptive
    reference: it adds a description of where the interval lies, never a success claim, an
    'at least delta' claim from a point estimate, or equivalence. The point estimate plays no
    part in the classification; if it falls outside its percentile interval this is flagged."""
    if not all(np.isfinite(v) for v in (estimate, ci_low, ci_high, delta)):
        raise ValueError("estimate, interval limits and reference must be finite")
    if ci_low > ci_high:
        raise ValueError("interval limits are in the wrong order")
    if ci_high < 0:
        primary = "SUPERIOR_TO_ZERO"
        text = "Adding history improved the Brier score (upper 95% limit below zero)."
    elif ci_low > 0:
        primary = "WORSE_THAN_ZERO"
        text = "Adding history worsened the Brier score (lower 95% limit above zero)."
    else:
        primary = "INCONCLUSIVE"
        text = ("The interval includes zero. This is not evidence of no improvement and does not "
                "establish equivalence.")
    # Position of the descriptive reference. Strict inequalities describe an interval that EXCLUDES -delta; a limit
    # equal to -delta means the (closed) interval contains the reference, and only that is said (v0.2-R1).
    if ci_high < -delta:
        position = "beyond_reference"
        ref = "The whole interval lies beyond the descriptive reference of -delta."
    elif ci_low > -delta:
        position = "excludes_reference"
        ref = ("The interval excludes improvements as large as the descriptive reference delta. "
               "This is not an equivalence finding.")
    elif ci_low < -delta < ci_high:
        position = "contains_reference"
        ref = ("The interval contains -delta: improvements smaller and larger than the descriptive "
               "reference are both compatible with the data.")
    else:
        position = "contains_reference_at_limit"
        ref = ("The interval contains -delta (the descriptive reference lies on an interval limit). "
               "Nothing further is stated about the reference.")
    return {"primary": primary, "statement": text, "reference_description": ref, "reference_position": position,
            "claims_at_least_delta": False, "claims_equivalence": False, "delta_reference": delta,
            "estimate_outside_interval": not (ci_low <= estimate <= ci_high)}


def primary_decision(diff, ids, weighting: str = "pair", reps: int = SP.BOOT_REPS, seed: int = SP.BOOT_SEED,
                     replicate_seed: int = SP.BOOT_SEED_REPLICATE) -> dict:
    """Primary result with a guard against Monte Carlo error at the decision boundary.
    The interval reported is the one from `seed`. The bootstrap is repeated with
    `replicate_seed`; if the two runs fall in different categories the result is INCONCLUSIVE."""
    a = cluster_bootstrap(diff, ids, weighting, reps, seed)
    b = cluster_bootstrap(diff, ids, weighting, reps, replicate_seed)
    return combine_seed_decisions(a, b)


def combine_seed_decisions(a: dict, b: dict) -> dict:
    ca = classify_delta_brier(a["estimate"], a["ci_low"], a["ci_high"])
    cb = classify_delta_brier(b["estimate"], b["ci_low"], b["ci_high"])
    out = {**a, **ca, "replicate_seed_ci": [b["ci_low"], b["ci_high"]], "monte_carlo_stable": ca["primary"] == cb["primary"]}
    if not out["monte_carlo_stable"]:
        out["primary"] = "INCONCLUSIVE"
        out["statement"] = ("The interval limit is so close to zero that two bootstrap runs disagree. Reported as "
                            "inconclusive; this is not evidence of no improvement and does not establish equivalence.")
    return out


def too_many_failed(failed: int, replicates: int) -> bool:
    """Strict rule in integers: the interval is withheld only when MORE than 5% of the replicates failed,
    i.e. failed * 20 > replicates. Exactly 5% (25 of 500) is reported; 26 of 500 is not."""
    num, den = SP.MAX_FAILED_REPLICATE_FRACTION
    return int(failed) * den > num * int(replicates)


EXPECTED_REPLICATE_FAILURES = (NotEstimable, np.linalg.LinAlgError, FloatingPointError)


def full_procedure_bootstrap(dev: pd.DataFrame, ev: pd.DataFrame, endpoint: str = SP.PRIMARY_ENDPOINT,
                             reps: int = SP.FULL_BOOT_REPS, seed: int = SP.FULL_BOOT_SEED, level: float = SP.CI_LEVEL,
                             **fit_kw) -> dict:
    """Secondary, descriptive: uncertainty of the WHOLE procedure. Each replicate resamples
    development women (all their rows, multiplicities kept) and evaluation women, then
    repeats every learned step: knots, imputation chain, both model fits, prediction.

    Seeds and refitting. One generator, seeded with `seed`, draws for replicate r, in this order: the development
    women, the evaluation women, and the imputation seed of that replicate. So the imputation chain is re-seeded in
    every replicate (it is not the primary chain replayed), and the whole run is reproducible from `seed` alone.

    Failure rule (fixed in advance). A replicate FAILS when the procedure reports a failed imputation or model fit, or
    when a learned step raises an expected estimability error (spec.NotEstimable and its subclasses, a singular
    matrix, a floating-point error): it is recorded with its reason and left out. Any other exception is a programming
    defect and is NOT caught. If more than 5% of the replicates fail (integer rule: failed * 20 > replicates) no
    interval is reported.

    Refused before anything is drawn: learning rows of evaluation women, scoring rows of development women, people in
    both sets, rows outside the analysis population, and rows that already carry bootstrap multiplicities.
    """
    if len(dev) == 0 or len(ev) == 0 or "_copy" in dev.columns or "_copy" in ev.columns:
        raise ValueError("full_procedure_bootstrap: both sets must be non-empty original rows, not resamples")
    G.require_disjoint(G.canonical_ids(dev["person_id"]), ev, "full_procedure_bootstrap")
    _require_development_women(dev, "full_procedure_bootstrap")
    if (D.participant_split(ev["person_id"]) != "evaluation").any():
        raise ValueError("full_procedure_bootstrap: rows of development-partition women were supplied for scoring")
    for part, name in ((dev, "learning rows"), (ev, "scoring rows")):
        require_analysis_rows(part, endpoint, f"full_procedure_bootstrap, {name}", fit_kw.get("history_terms"))
        G.require_unique_visits(part, f"full_procedure_bootstrap, {name}")
    rng = np.random.default_rng(seed)
    dev_ids, ev_ids = dev["person_id"].unique(), ev["person_id"].unique()
    dev_g = {i: g for i, g in dev.groupby("person_id")}
    ev_g = {i: g for i, g in ev.groupby("person_id")}
    out = np.full(reps, np.nan)
    reasons: dict[str, int] = {}
    n_failed = 0
    for r in range(reps):
        dboot = pd.concat([dev_g[i].assign(_copy=c) for c, i in enumerate(rng.choice(dev_ids, len(dev_ids)))], ignore_index=True)
        eboot = pd.concat([ev_g[i].assign(_copy=c) for c, i in enumerate(rng.choice(ev_ids, len(ev_ids)))], ignore_index=True)
        chain_seed = int(rng.integers(1 << 31))
        why = None
        try:
            proc = fit_procedure(dboot, endpoint, seed=chain_seed, **fit_kw)
            if proc["fit_failed"]:
                why = f"procedure failed at stage {proc.get('failure_stage') or 'model_fit'}"
            else:
                pred = predict_procedure(proc, eboot)
                out[r] = np.asarray(paired_loss_difference(pred["y"], pred["p_M1"], pred["p_M2"])).mean()
        except EXPECTED_REPLICATE_FAILURES as e:
            why = f"{type(e).__name__}"
        if why is not None:
            n_failed += 1
            reasons[why] = reasons.get(why, 0) + 1
    ok = out[~np.isnan(out)]
    if n_failed + len(ok) != reps:
        raise RuntimeError("replicate accounting is inconsistent")          # a defect, not a failed replicate
    a = (1 - level) / 2
    report = not too_many_failed(n_failed, reps) and len(ok) >= 2
    status = "reported" if report else ("not reported: too many failed replicates" if too_many_failed(n_failed, reps)
                                        else "not reported: fewer than two successful replicates")
    return {"estimates": out, "replicates": reps, "failed_replicates": n_failed, "share_failed": n_failed / reps,
            "failure_reasons": reasons, "seed": seed,
            "ci_low": float(np.quantile(ok, a)) if report else None, "ci_high": float(np.quantile(ok, 1 - a)) if report else None,
            "status": status}


def calibration(y, p) -> dict:
    """Calibration-in-the-large (intercept with logit(p) as offset) and calibration slope.
    Returns NaN with a reason when the quantity cannot be estimated."""
    G.require_aligned("calibration", y=y, p=p)
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), 1e-8, 1 - 1e-8)
    if y.min() == y.max():
        return {"intercept": np.nan, "slope": np.nan, "oe": np.nan, "status": "not estimable: one outcome class"}
    lp = logit(p)
    a = 0.0
    for _ in range(100):
        q = expit(a + lp)
        step = (y - q).sum() / (q * (1 - q)).sum()
        a += step
        if abs(step) < 1e-10:
            break
    f = fit_logistic(lp.reshape(-1, 1), y)
    if f["separation_suspected"]:
        return {"intercept": float(a), "slope": np.nan, "oe": float(y.mean() / p.mean()),
                "status": "slope not estimable: separation or non-convergence"}
    return {"intercept": float(a), "slope": float(f["beta"][1]), "oe": float(y.mean() / p.mean()), "status": "estimable"}


def _probabilities(name: str, p) -> np.ndarray:
    """Finite observation probabilities in (0, 1]. NaN, inf, 0 and values above 1 are errors, never 'no flag'."""
    x = np.asarray(p, float)
    if x.ndim != 1 or x.size == 0 or not np.isfinite(x).all() or ((x <= 0) | (x > 1)).any():
        raise ValueError(f"{name}: observation probabilities must be finite and in (0, 1]")
    return x


def learn_truncation_bounds(p_observed_development, p_marginal, truncation=SP.IPCW_TRUNCATION) -> tuple[float, float]:
    """Truncation limits of the stabilised weights: the `truncation` percentiles of the DEVELOPMENT weights of
    observed pairs. This is the only place where limits are learned; evaluation weights are clipped to them."""
    raw = float(_probabilities("p_marginal", [p_marginal])[0]) / _probabilities("development observation probabilities", p_observed_development)
    lo, hi = (float(x) for x in np.quantile(raw, truncation))
    if not (np.isfinite(lo) and np.isfinite(hi) and 0 < lo <= hi):
        raise ValueError("truncation limits are not finite and ordered")
    return lo, hi


def ipcw_weights(p_observed: np.ndarray, p_marginal, bounds: tuple[float, float] | None = None) -> dict:
    """Stabilised inverse-probability-of-observation weights for pairs with an observed
    outcome: w = p_marginal / p_observed, truncated to `bounds`.
    `bounds` are REQUIRED and must be the limits learned in development (learn_truncation_bounds /
    fit_observation_model). v0.2 computed them from the rows supplied when they were omitted, so an evaluation
    distribution could move its own limits; that route is closed.
    Rejects non-finite probabilities and weights. Returns weights and the diagnostics of the OBSERVED pairs; the
    support of the complete risk set is reported by observation_support."""
    if bounds is None:
        raise ValueError("truncation bounds are required: learn them from development weights (learn_truncation_bounds) "
                         "and pass them unchanged to evaluation")
    p = _probabilities("observation probabilities", p_observed)
    pm = np.broadcast_to(np.asarray(p_marginal, float), p.shape)
    _probabilities("p_marginal", pm)
    lo, hi = (float(x) for x in bounds)
    if not (np.isfinite(lo) and np.isfinite(hi) and 0 < lo <= hi):
        raise ValueError("truncation limits must be finite, positive and ordered")
    raw = pm / p
    w = np.clip(raw, lo, hi)
    if not np.isfinite(w).all():
        raise ValueError("non-finite weights")
    return {"weights": w, "mean_weight": float(w.mean()), "max_weight": float(w.max()),
            "kish_effective_n": float(w.sum() ** 2 / (w ** 2).sum()), "n": int(len(w)), "bounds": (lo, hi),
            "share_truncated": float(((raw < lo) | (raw > hi)).mean()),
            "share_below_positivity_floor": float((p < SP.IPCW_POSITIVITY_FLOOR).mean()),
            "positivity_flag": bool((p < SP.IPCW_POSITIVITY_FLOOR).any())}


def observation_support(p_at_risk) -> dict:
    """Support of the observation model over the COMPLETE risk set (index rows with and without an observed outcome).
    `n_at_risk` is an exact count: protect it before any export."""
    p = _probabilities("observation probabilities of the risk set", p_at_risk)
    q = np.quantile(p, [0.01, 0.05, 0.5])
    return {"n_at_risk": int(len(p)), "p_min": float(p.min()), "p_q01": float(q[0]), "p_q05": float(q[1]), "p_median": float(q[2]),
            "share_below_positivity_floor": float((p < SP.IPCW_POSITIVITY_FLOOR).mean()),
            "positivity_flag": bool((p < SP.IPCW_POSITIVITY_FLOOR).any())}


def at_risk_population(p: pd.DataFrame, endpoint: str = SP.PRIMARY_ENDPOINT) -> pd.DataFrame:
    """Index rows at which a prediction could be issued (valid, dated WAKEUP_t; depth >= 1),
    whether or not the next-visit outcome was later observed. Denominator of S7."""
    return p[p["at_risk_index"] & D.endpoint_mask(p, endpoint) & (p["hist_depth"] >= 1)].copy()


def _require_at_risk_rows(rows: pd.DataFrame, endpoint: str, what: str) -> None:
    ok = rows["at_risk_index"].fillna(False).astype(bool) & D.endpoint_mask(rows, endpoint).fillna(False).astype(bool) & (rows["hist_depth"] >= 1)
    if not ok.all() or rows.duplicated(["person_id", "visit"]).any():
        raise ValueError(f"{what}: rows must be distinct index rows of the endpoint-{endpoint} risk set (at_risk_population)")


def _observation_p(fits: list[dict], proc: dict, rows: pd.DataFrame) -> np.ndarray:
    P = []
    for k, comp in enumerate(proc["imputer"].transform(I.imputation_frame(rows), I.row_keys(rows))):
        r = rows.copy()
        r[comp.columns] = comp.to_numpy()
        X, _ = D.design_matrix(r, "M2", proc["endpoint"], proc["knots"])
        P.append(predict_logistic(fits[k]["beta"], X))
    return aggregate_probabilities(np.vstack(P))


def fit_observation_model(proc: dict, at_risk_train: pd.DataFrame) -> dict:
    """S7 observation model, development rows only: logistic regression of R (next-visit
    outcome observed and eligible) on the M2 terms at the index. Covariates are completed
    with the frozen imputer of `proc`; one fit per imputation. Also fixes, from development
    weights, the truncation bounds applied later to evaluation weights.
    A failed fit (non-convergence, suspected separation, R with one class) returns fit_failed = True WITHOUT
    truncation bounds; observation_probability then refuses to use it."""
    _require_development_women(at_risk_train, "fit_observation_model")
    if proc.get("fit_failed", False):
        raise ProcedureFailed(proc.get("failure_stage") or "model_fit", "the prediction procedure failed; S7 cannot be built on it")
    _require_at_risk_rows(at_risk_train, proc["endpoint"], "fit_observation_model")
    r_obs = at_risk_train["eligible"].to_numpy(float)
    base = {"n_at_risk": int(len(r_obs)), "p_marginal": float(r_obs.mean()), "fits": [], "truncation_bounds": None,
            "train_person_ids": frozenset(G.canonical_ids(at_risk_train["person_id"])),
            "fit_failed": True, "failure_reason": None}
    if r_obs.min() == r_obs.max():
        return {**base, "failure_reason": "every index row of the risk set has the same observation status"}
    fits = []
    for comp in proc["imputer"].transform(I.imputation_frame(at_risk_train), I.row_keys(at_risk_train)):
        rows = at_risk_train.copy()
        rows[comp.columns] = comp.to_numpy()
        X, _ = D.design_matrix(rows, "M2", proc["endpoint"], proc["knots"])
        fits.append(fit_logistic(X, r_obs))
    base["fits"] = fits
    flagged = [k for k, f in enumerate(fits) if f["separation_suspected"]]
    if flagged:
        return {**base, "failure_reason": f"non-convergence or suspected separation in imputation(s) {flagged}"}
    p_dev = _observation_p(fits, proc, at_risk_train[at_risk_train["eligible"]])
    return {**base, "truncation_bounds": learn_truncation_bounds(p_dev, base["p_marginal"]), "fit_failed": False,
            "support_development": observation_support(_observation_p(fits, proc, at_risk_train))}


def observation_probability(obs: dict, proc: dict, rows: pd.DataFrame) -> np.ndarray:
    """Predicted probability that the next-visit outcome is observed, averaged over imputations.
    A generic scorer for learning or new rows: it makes no unseen-person claim (s7_weights does, and checks it).
    Nothing is refitted. A failed observation model and
    non-finite probabilities are refused."""
    if obs.get("fit_failed", True) or obs.get("truncation_bounds") is None:
        raise ProcedureFailed("observation_model", obs.get("failure_reason") or "the observation model has no valid development fit")
    return _probabilities("observation probabilities", _observation_p(obs["fits"], proc, rows))


def s7_weights(obs: dict, proc: dict, at_risk_rows: pd.DataFrame) -> dict:
    """The S7 evaluation route in one call, for the risk set of people not used for learning.
      support            observation_support over ALL index rows at risk (observed or not)
      weights            stabilised weights of the OBSERVED pairs, clipped to the DEVELOPMENT limits in `obs`
      weight_diagnostics ipcw_weights diagnostics of those pairs (Kish size describes pair weights, not women)
    Nothing here can move the truncation limits: they are read from the development fit."""
    _require_at_risk_rows(at_risk_rows, proc["endpoint"], "s7_weights")
    G.require_disjoint(proc["train_person_ids"] | obs["train_person_ids"], at_risk_rows, "s7_weights")
    p_all = observation_probability(obs, proc, at_risk_rows)
    seen = at_risk_rows["eligible"].to_numpy(bool)
    if not seen.any():
        raise NotEstimable("S7: no index row of the risk set has an observed outcome")
    w = ipcw_weights(p_all[seen], obs["p_marginal"], bounds=obs["truncation_bounds"])
    return {"support": observation_support(p_all), "weights": pd.Series(w.pop("weights"), index=at_risk_rows.index[seen]),
            "weight_diagnostics": w, "bounds_source": "development"}


def weighted_delta_brier(diff, weights) -> float:
    G.require_aligned("weighted_delta_brier", diff=diff, weights=weights)
    d, w = _complete("paired loss differences", diff), _complete("weights", weights)
    if len(d) != len(w) or (w < 0).any() or not w.sum() > 0:
        raise ValueError("weights must be non-negative, one per pair, with a positive sum")
    return float((w * d).sum() / w.sum())
