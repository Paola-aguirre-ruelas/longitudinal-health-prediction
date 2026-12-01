"""Multiple imputation by chained equations with a FROZEN chain.

Specification (complete; nothing is tuned):
  Targets      TRBLSLE, WAKEARL, HOTFLAS, NITESWE, CESD, AGE, BMI  -> predictive mean matching (PMM, 5 donors)
               HT_PM, BCP_PM                                       -> Bayesian logistic regression draw
  Predictors   for each target: the other eight targets (linear) plus the complete
               auxiliaries W2..W5 (current WAKEUP level indicators) and YEARS.
               Never: the outcome, anything from visit t+1, history terms, race, any
               other visit of the same woman. Rows are imputed cross-sectionally.
  Domains      PMM returns values observed in the training rows, so every imputed value is
               inside the variable's validated domain. Binary targets are drawn in {0, 1}.
  Structural   WAKEUP_t, YEARS and the history terms are never imputed. A missing value in
               an auxiliary column is an error, not something to fill.
  Chains       m = 20 independent chains, 10 sweeps each, fixed visiting order, seeds
               derived from (MICE_SEED, chain). Missing cells start from a random draw of
               the observed training values.
  Fit          `fit` sees training rows only (development, or the training folds in CV).
  New rows     `transform` never refits. For chain k it runs as many sweeps as the fitted
               chain (10, or 20 after the convergence rule) over the row's own missing cells with the chain-k models and donor pools frozen at the end of
               `fit`. Random numbers are keyed by (seed, chain, row key), so the result for
               a row does not depend on which other rows are in the batch or on their order.
  Use          imputation k of a row is paired with the model fitted on completed training
               set k; the m predicted PROBABILITIES are averaged (evaluate).
  Diagnostics  per chain and sweep, the mean of the imputed training values of each
               target; Gelman-Rubin R-hat over the second half of the sweeps. Each target gets a STATUS
               (see FrozenMICE.diagnostics); constant chains that disagree are non-convergent (R-hat = inf),
               never 1.0.
  Failures     too few observed values or a singular imputation model raise spec.EstimabilityError.
"""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
from scipy.special import expit

from . import spec as SP


def _row_seed(seed: int, chain: int, key) -> np.random.Generator:
    h = hashlib.sha256(f"{seed}:{chain}:{key}".encode()).digest()
    return np.random.default_rng(np.frombuffer(h[:16], dtype=np.uint32))


def _ols_draw(X, y, rng, ridge):
    """Bayesian linear regression draw (mice 'norm'): returns beta_hat, beta_star."""
    xtx = X.T @ X
    pen = ridge * np.diag(np.diag(xtx)) + 1e-10 * np.eye(X.shape[1])
    v = np.linalg.inv(xtx + pen)
    bhat = v @ X.T @ y
    df = max(len(y) - X.shape[1], 1)
    sigma = np.sqrt(((y - X @ bhat) ** 2).sum() / rng.chisquare(df))
    bstar = bhat + sigma * np.linalg.cholesky((v + v.T) / 2) @ rng.standard_normal(X.shape[1])
    return bhat, bstar


def _logit_draw(X, y, rng, ridge):
    """Ridge-stabilised logistic fit (Newton) and a normal-approximation posterior draw."""
    b = np.zeros(X.shape[1])
    pen = ridge * np.eye(X.shape[1]) * len(y)
    converged = False
    for _ in range(50):
        p = expit(X @ b)
        h = (X * (p * (1 - p))[:, None]).T @ X + pen
        step = np.linalg.solve(h, X.T @ (y - p) - pen @ b)
        b += step
        if np.abs(step).max() < 1e-9:
            converged = True
            break
    p = expit(X @ b)
    v = np.linalg.inv((X * (p * (1 - p))[:, None]).T @ X + pen)
    return b, b + np.linalg.cholesky((v + v.T) / 2) @ rng.standard_normal(X.shape[1]), converged


def _pmm_pick(yhat_new, pool_pred, pool_val, u, donors):
    """For each new predicted mean take the `donors` nearest training predictions (pool
    sorted by prediction) and choose one with the uniform number u in [0, 1)."""
    n = len(pool_pred)
    k = min(donors, n)
    pos = np.searchsorted(pool_pred, yhat_new)
    offs = np.arange(-k, k)
    cand = np.clip(pos[:, None] + offs[None, :], 0, n - 1)
    dist = np.abs(pool_pred[cand] - yhat_new[:, None])
    # distinct candidates only: clipped duplicates get infinite distance except their first copy
    dup = np.zeros_like(cand, dtype=bool)
    dup[:, 1:] = cand[:, 1:] == cand[:, :-1]
    dist[dup] = np.inf
    order = np.argsort(dist, axis=1, kind="stable")[:, :k]
    choice = np.minimum((u * k).astype(int), k - 1)
    return pool_val[cand[np.arange(len(yhat_new)), order[np.arange(len(yhat_new)), choice]]]


class FrozenMICE:
    def __init__(self, targets: dict | None = None, aux: list[str] | None = None, m: int = SP.MICE_M,
                 n_iter: int = SP.MICE_ITER, donors: int = SP.MICE_DONORS, seed: int = SP.MICE_SEED,
                 ridge: float = SP.MICE_RIDGE):
        self.targets = dict(SP.IMPUTE_TARGETS if targets is None else targets)
        self.aux = list(SP.IMPUTE_AUX if aux is None else aux)
        self.m, self.n_iter, self.donors, self.seed, self.ridge = m, n_iter, donors, seed, ridge
        self.names = list(self.targets)
        self.fitted_ = False

    # ------------------------------------------------------------ helpers
    def _check(self, df: pd.DataFrame):
        for c in df.columns:
            low = str(c).lower()
            if any(s in low for s in SP.FORBIDDEN_SUBSTRINGS) or str(c) in SP.RETIRED or low.startswith("hist_"):
                raise ValueError(f"column not allowed in the imputation model: {c}")
        miss = [c for c in self.names + self.aux if c not in df.columns]
        if miss:
            raise ValueError(f"imputation frame lacks columns {miss}")
        if df[self.aux].isna().any().any():
            raise ValueError("auxiliary columns (current WAKEUP level, YEARS) are required and never imputed: "
                             "a missing value there is structural, not imputable")

    def _x(self, Z: np.ndarray, A: np.ndarray, j: int) -> np.ndarray:
        keep = self.keep_[j]
        return np.column_stack([np.ones(len(Z)), np.delete(Z, j, axis=1), A])[:, keep]

    # ------------------------------------------------------------ fit (training rows only)
    def fit(self, df: pd.DataFrame) -> "FrozenMICE":
        self._check(df)
        Z0 = df[self.names].to_numpy(float)
        A = df[self.aux].to_numpy(float)
        M = np.isnan(Z0)
        self.n_train_ = len(df)
        self.obs_ = [np.sort(Z0[~M[:, j], j]) for j in range(len(self.names))]
        if any(len(o) < 2 for o in self.obs_):
            raise SP.EstimabilityError("a target has fewer than two observed training values")
        # Predictor columns that carry no information in the training rows are dropped, deterministically:
        # constant targets, and auxiliaries that are constant or an exact linear combination of the intercept
        # and earlier auxiliaries (W4, W5 in an endpoint-B fit; W4 + W5 = 1 in a persistence fit).
        basis, aux_keep = np.ones((len(A), 1)), []
        for q in range(A.shape[1]):
            cand = np.column_stack([basis, A[:, q]])
            if np.linalg.matrix_rank(cand) > basis.shape[1]:
                basis = cand
                aux_keep.append(True)
            else:
                aux_keep.append(False)
        varying = np.r_[True, np.nanstd(Z0, axis=0) > 0, aux_keep]
        self.keep_ = []
        for j in range(len(self.names)):
            k = np.delete(varying, j + 1)
            self.keep_.append(k)
        self.models_, self.completed_, trace = [], [], np.full((self.m, self.n_iter, len(self.names)), np.nan)
        for c in range(self.m):
            rng = np.random.default_rng([self.seed, c])
            Z = Z0.copy()
            for j in range(len(self.names)):
                Z[M[:, j], j] = rng.choice(self.obs_[j], size=int(M[:, j].sum()))
            for it in range(self.n_iter):
                chain = []
                for j, name in enumerate(self.names):
                    X = self._x(Z, A, j)
                    o = ~M[:, j]
                    try:
                        draw = (_ols_draw if self.targets[name] == "pmm" else _logit_draw)(X[o], Z[o, j], rng, self.ridge)
                    except np.linalg.LinAlgError as e:      # expected in degenerate resamples: typed, never swallowed
                        raise SP.EstimabilityError(f"imputation model for {name} is singular (chain {c}, sweep {it})") from e
                    if not all(np.isfinite(b).all() for b in draw[:2]):
                        raise SP.EstimabilityError(f"imputation model for {name} has non-finite coefficients (chain {c}, sweep {it})")
                    if self.targets[name] == "pmm":
                        bhat, bstar = draw
                        pred = X[o] @ bhat
                        srt = np.argsort(pred, kind="stable")
                        model = {"kind": "pmm", "beta": bstar, "pool_pred": pred[srt], "pool_val": Z[o, j][srt]}
                        if M[:, j].any():
                            Z[M[:, j], j] = _pmm_pick(X[M[:, j]] @ bstar, model["pool_pred"], model["pool_val"],
                                                      rng.random(int(M[:, j].sum())), self.donors)
                    else:
                        _, bstar, conv = draw
                        model = {"kind": "logit", "beta": bstar, "converged": conv}
                        if M[:, j].any():
                            Z[M[:, j], j] = (rng.random(int(M[:, j].sum())) < expit(X[M[:, j]] @ bstar)).astype(float)
                    chain.append(model)
                    if M[:, j].any():
                        trace[c, it, j] = Z[M[:, j], j].mean()
            self.models_.append(chain)                     # models of the final sweep: frozen
            self.completed_.append(pd.DataFrame(Z, columns=self.names, index=df.index))
        self.trace_ = trace
        self.n_missing_train_ = M.sum(axis=0)
        self.fitted_ = True
        return self

    def completed(self, k: int) -> pd.DataFrame:
        """Training rows, imputation k (in-chain values; observed cells untouched)."""
        return self.completed_[k].copy()

    # ------------------------------------------------------------ new observations: no refitting
    def transform(self, df: pd.DataFrame, row_keys) -> list[pd.DataFrame]:
        """m completed copies of `df`. `row_keys` identifies each row (for example
        'person_id:visit') and seeds its random numbers; results are batch-invariant."""
        if not self.fitted_:
            raise RuntimeError("fit on training rows first")
        self._check(df)
        Z0 = df[self.names].to_numpy(float)
        A = df[self.aux].to_numpy(float)
        M = np.isnan(Z0)
        keys = list(row_keys)
        if len(keys) != len(df):
            raise ValueError("row_keys must have one key per row")
        need = np.flatnonzero(M.any(axis=1))
        out = []
        for c in range(self.m):
            Z = Z0.copy()
            if len(need):
                U = np.stack([_row_seed(self.seed, c, keys[i]).random((self.n_iter + 1, len(self.names))) for i in need])
                Zs, As, Ms = Z[need], A[need], M[need]
                for j in range(len(self.names)):
                    mj = Ms[:, j]
                    if mj.any():
                        o = self.obs_[j]
                        Zs[mj, j] = o[np.minimum((U[mj, 0, j] * len(o)).astype(int), len(o) - 1)]
                for it in range(self.n_iter):
                    for j, name in enumerate(self.names):
                        mj = Ms[:, j]
                        if not mj.any():
                            continue
                        model = self.models_[c][j]
                        X = self._x(Zs, As, j)[mj]
                        u = U[mj, it + 1, j]
                        if model["kind"] == "pmm":
                            Zs[mj, j] = _pmm_pick(X @ model["beta"], model["pool_pred"], model["pool_val"], u, self.donors)
                        else:
                            Zs[mj, j] = (u < expit(X @ model["beta"])).astype(float)
                Z[need] = Zs
            out.append(pd.DataFrame(Z, columns=self.names, index=df.index))
        return out

    # ------------------------------------------------------------ diagnostics
    def diagnostics(self, rhat_threshold: float = SP.MICE_RHAT_THRESHOLD) -> pd.DataFrame:
        """Per target: training cells imputed, chain-mean range at the last sweep, R-hat of the chain means over the
        second half of the sweeps, and a status:
          no_imputed_cells       nothing was imputed in training: there is no chain to diagnose (R-hat NaN; not a failure)
          constant_identical     every chain constant at the SAME value (R-hat 1.0; converged)
          constant_disagreeing   every chain constant, at DIFFERENT values (R-hat inf; not converged). v0.2 returned 1.0
          incomplete_chains      a chain or sweep is missing for a target that was imputed (R-hat NaN; not converged)
          not_assessable         fewer than 2 chains or fewer than 2 retained sweeps (test-size runs; R-hat NaN)
          not_converged          R-hat above the threshold
          ok                     R-hat at or below the threshold
        `frozen_models_converged` is False when a frozen logistic imputation model did not converge."""
        rows = []
        half = self.trace_[:, self.n_iter // 2:, :]
        n = half.shape[1]
        for j, name in enumerate(self.names):
            x = half[:, :, j]
            imputed = int(self.n_missing_train_[j])
            rhat, lo, hi = float("nan"), float("nan"), float("nan")
            if imputed == 0:
                status = "no_imputed_cells"
            elif np.isnan(x).any() or x.size == 0:
                status = "incomplete_chains"
            else:
                lo, hi = float(x[:, -1].min()), float(x[:, -1].max())
                if n < 2 or x.shape[0] < 2:
                    status = "not_assessable"
                else:
                    w = float(x.var(axis=1, ddof=1).mean())
                    b = float(n * x.mean(axis=1).var(ddof=1))
                    if w > 0:
                        rhat = float(np.sqrt(((n - 1) / n * w + b / n) / w))
                        status = "not_converged" if rhat > rhat_threshold else "ok"
                    elif b > 0:
                        rhat, status = float("inf"), "constant_disagreeing"
                    else:
                        rhat, status = 1.0, "constant_identical"
            rows.append({"target": name, "kind": self.targets[name], "train_cells_imputed": imputed, "rhat": rhat,
                         "last_sweep_chain_mean_min": lo, "last_sweep_chain_mean_max": hi,
                         "frozen_models_converged": all(c[j].get("converged", True) for c in self.models_), "status": status})
        return pd.DataFrame(rows)


NOT_CONVERGED = ("not_converged", "constant_disagreeing", "incomplete_chains")


def convergence_verdict(diag: pd.DataFrame, require_assessable: bool = True) -> dict:
    """One decision from the per-target diagnostics. `require_assessable` (always True for real data) also rejects a
    configuration too small to compute R-hat. Returns {ok, reasons, rhat_max}."""
    reasons = [f"{r.target}: {r.status}" for r in diag.itertuples() if r.status in NOT_CONVERGED]
    if require_assessable:
        reasons += [f"{r.target}: not_assessable" for r in diag.itertuples() if r.status == "not_assessable"]
    reasons += [f"{r.target}: logistic imputation model not converged" for r in diag.itertuples() if not r.frozen_models_converged]
    finite = diag["rhat"].dropna()
    return {"ok": not reasons, "reasons": reasons, "rhat_max": float(finite.max()) if len(finite) else float("nan")}


def imputation_frame(rows: pd.DataFrame) -> pd.DataFrame:
    """Columns the imputer may see for index rows: the nine targets and the complete
    auxiliaries (indicators of the current WAKEUP level, YEARS). Nothing else."""
    out = rows[list(SP.IMPUTE_TARGETS)].copy()
    for lev in (2, 3, 4, 5):
        out[f"W{lev}"] = (rows["W"] == lev).astype(float).where(rows["W"].notna())
    out["YEARS"] = rows["YEARS"]
    return out


def row_keys(rows: pd.DataFrame) -> list[str]:
    return [f"{int(i)}:{int(v)}" for i, v in zip(rows["person_id"], rows["visit"])]
