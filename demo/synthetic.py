"""Artificial cohort in the cleaned long schema. ARTIFICIAL DATA ONLY.

Every number below is arbitrary. Nothing is read from, fitted to or calibrated on SWAN. The generator contains a
stable person-level component and an occasion-specific one, so a gain from history is built in by construction, and
the settings are deliberately unrealistic (a very strong stable component, a very common outcome).
The demonstration shows that the pipeline runs, and says nothing about midlife women, SWAN or any mechanism.
"""
import numpy as np
import pandas as pd


def make_long(n_people: int = 600, n_visits: int = 11, seed: int = 7, stable_sd: float = 2.5, miss: float = 0.05) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    u, dep = rng.normal(0, stable_sd, n_people), rng.normal(0, 1, n_people)
    age0, bmi0 = rng.integers(42, 53, n_people), np.clip(rng.normal(28, 6, n_people), 16, 60)
    last = np.where(rng.random(n_people) < 0.25, rng.integers(1, n_visits, n_people), n_visits - 1)
    cuts, out = np.array([-0.9, -0.4, 0.0, 0.6]), []
    level = lambda x: (np.digitize(x, cuts) + 1).astype(float)
    for v in range(n_visits):
        n = n_people
        z = (u + rng.standard_normal(n)) / np.sqrt(stable_sd ** 2 + 1)
        vm = 0.1 * v - 0.6 + rng.standard_normal(n)
        interview = np.zeros(n) if v == 0 else 365.0 * v + rng.integers(-40, 41, n)
        d = pd.DataFrame({"person_id": np.arange(n), "visit": v, "W": level(z),
                          "TRBLSLE": level(0.6 * z + 0.9 * rng.standard_normal(n)), "WAKEARL": level(0.7 * z + 0.8 * rng.standard_normal(n)),
                          "HOTFLAS": level(vm), "NITESWE": level(vm - 0.2 + 0.5 * rng.standard_normal(n)),
                          "CESD": np.clip(np.round(10 + 6 * dep + 2 * z + 3 * rng.standard_normal(n)), 0, 60), "AGE": (age0 + v).astype(float),
                          "BMI": np.round(bmi0 + 0.2 * v + rng.normal(0, 0.8, n), 1), "HT_PM": (rng.random(n) < 0.10 + 0.01 * v).astype(float),
                          "BCP_PM": (rng.random(n) < 0.05).astype(float), "INTDAY": interview,
                          "SAADAY": interview + np.where(rng.random(n) < 0.15, rng.integers(1, 30, n), 0),
                          "PHYDAY": interview + np.where(rng.random(n) < 0.15, rng.integers(1, 45, n), 0)})
        for c in ("W", "TRBLSLE", "WAKEARL", "HOTFLAS", "NITESWE", "CESD", "BMI", "HT_PM", "BCP_PM"):
            d.loc[rng.random(n) < miss / (3 if c == "W" else 2), c] = np.nan
        if v:
            d.loc[rng.random(n) < 0.01, "SAADAY"] = np.nan
        out.append(d[(v <= last) & ((v == 0) | (rng.random(n) > 0.04))])
    long = pd.concat(out, ignore_index=True).sort_values(["person_id", "visit"]).reset_index(drop=True)
    for c in ("W", "TRBLSLE", "WAKEARL", "HOTFLAS", "NITESWE", "CESD", "AGE", "BMI", "HT_PM", "BCP_PM"):
        long[f"{c}_reason"] = np.where(long[c].notna(), "valid", "missing")
    return long.assign(INT_CONTENT=True, mode="synthetic", HT_SINCE=np.nan, BCP_SINCE=np.nan, race_baseline=np.nan, _source="SYNTHETIC")
