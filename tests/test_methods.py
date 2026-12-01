"""Minimal methodological tests. Artificial data only. Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "demo")]
from lhp import design as D, evaluate as E, impute as I, measures as M, spec as SP  # noqa: E402
from synthetic import make_long  # noqa: E402

LONG = make_long(300, seed=3)
INDEX = D.build_index_frame(LONG)
PAIRS = D.build_pairs(INDEX)
PART = D.participant_split(PAIRS["person_id"])
POP = D.analysis_population(PAIRS, "B")
DEV, EV = POP[PART[POP.index] == "development"], POP[PART[POP.index] == "evaluation"]
PROC = E.fit_procedure(DEV, "B", m=3, n_iter=4)
PRED = E.predict_procedure(PROC, EV)


class Time(unittest.TestCase):
    def test_future_visits_never_change_index_time_values(self):
        self.assertEqual(int(D.future_invariance_check(LONG, cuts=(1, 4, 8))["cells_changed"].sum()), 0)

    def test_history_uses_strictly_earlier_answers(self):
        g = INDEX[(INDEX["visit"] == 0)]
        self.assertTrue((g["hist_depth"].dropna() == 0).all())
        h = D._history(np.array([0., 1, 2]), np.array([5., 2, 4]), np.array([0., 365, 730]))
        c = D.HISTORY_COLS.index
        self.assertEqual((h[2, c("hist_depth")], h[2, c("hist_last_W")], h[2, c("hist_prop_ge4")]), (2, 2, 0.5))

    def test_values_dated_after_the_index_are_not_admitted(self):
        f = D.build_index_frame(LONG, SP.INDEX_STRICT)
        late = f["PHYDAY"] > f["SAADAY"]
        self.assertTrue(late.any() and f.loc[late, "BMI"].isna().all())

    def test_recall_window_and_skipped_visits(self):
        e = PAIRS[PAIRS["eligible"]]
        self.assertTrue((e["horizon"] > 14).all())
        one = LONG[(LONG["person_id"] == LONG["person_id"].iloc[0]) & LONG["visit"].isin([0, 2])]
        self.assertFalse(D.build_pairs(D.build_index_frame(one))["eligible"].any())


class Population(unittest.TestCase):
    def test_primary_population(self):
        self.assertTrue((POP["W"] < 4).all() and (POP["hist_depth"] >= 1).all())

    def test_first_observed_onset_has_constant_share_and_one_history_term(self):
        f = D.analysis_population(PAIRS, "first_onset")
        self.assertTrue((f["hist_prop_ge4"] == 0).all())
        self.assertEqual(SP.HISTORY_TERMS["first_onset"], ["hist_last_W"])

    def test_partition_is_person_disjoint_and_deterministic(self):
        self.assertFalse(set(DEV["person_id"]) & set(EV["person_id"]))
        again = D.participant_split(PAIRS["person_id"].astype(float).sample(frac=1, random_state=1)).sort_index()
        self.assertTrue((again == PART).all())

    def test_nothing_is_learned_from_evaluation_people(self):
        with self.assertRaises(ValueError):
            E.fit_procedure(POP, "B", m=2, n_iter=2)

    def test_cross_validation_folds_are_grouped(self):
        f = D.cv_fold(DEV["person_id"], PART[DEV.index])
        self.assertTrue((f.groupby(DEV["person_id"]).nunique() == 1).all())


class Models(unittest.TestCase):
    def test_parameter_counts_and_nesting(self):
        a, b = PROC["fits"]["M1"][0]["names"], PROC["fits"]["M2"][0]["names"]
        self.assertEqual((len(a), len(b)), (13, 15))
        self.assertEqual(b, a + ["hist_last_W", "hist_prop_ge4"])

    def test_forbidden_term_is_refused(self):
        with self.assertRaises(ValueError):
            D.design_matrix(DEV, "M2", "B", PROC["knots"], history_terms=["W_next"])

    def test_logistic_matches_score_equations_and_flags_separation(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=(500, 2))
        y = (rng.random(500) < 1 / (1 + np.exp(-x[:, 0]))).astype(float)
        f = E.fit_logistic(x, y)
        self.assertLess(np.abs(np.column_stack([np.ones(500), x]).T @ (y - E.predict_logistic(f["beta"], x))).max(), 1e-6)
        self.assertTrue(E.fit_logistic(x[:, :1], (x[:, 0] > 0).astype(float))["separation_suspected"])

    def test_m1_and_m2_score_identical_rows(self):
        self.assertEqual(len(PRED), len(EV))
        self.assertTrue(np.isfinite(PRED[["p_M1", "p_M2"]].to_numpy()).all())

    def test_probabilities_are_averaged(self):
        self.assertAlmostEqual(E.aggregate_probabilities(np.array([[0.1], [0.9], [0.2]]))[0], 0.4)


class Imputation(unittest.TestCase):
    def test_outcome_and_history_are_refused(self):
        f = I.imputation_frame(DEV)
        for c in ("event", "hist_last_W", "W_next"):
            with self.assertRaises(ValueError):
                I.FrozenMICE(m=1, n_iter=1).fit(f.assign(**{c: 1.0}))

    def test_new_rows_do_not_depend_on_the_batch(self):
        f, k = I.imputation_frame(EV), I.row_keys(EV)
        whole = PROC["imputer"].transform(f, k)[0]
        half = PROC["imputer"].transform(f.iloc[::-2], k[::-2])[0]
        pd.testing.assert_frame_equal(whole.loc[half.index], half)

    def test_changing_evaluation_outcomes_changes_no_prediction(self):
        q = E.predict_procedure(PROC, EV.assign(event=1 - EV["event"]))
        np.testing.assert_array_equal(q["p_M2"], PRED["p_M2"])


class Inference(unittest.TestCase):
    D4, IDS = np.array([1., 1, 1, -1]), np.array([1, 1, 1, 2])

    def test_paired_loss(self):
        self.assertAlmostEqual(E.paired_loss_difference([1], [0.5], [0.8])[0], 0.04 - 0.25)
        with self.assertRaises(ValueError):
            E.paired_loss_difference([1, 0], [0.5, np.nan], [0.8, 0.1])

    def test_pair_and_person_weighting_are_different_estimands(self):
        self.assertEqual(E.delta_brier(self.D4, self.IDS, "pair"), 0.5)
        self.assertEqual(E.delta_brier(self.D4, self.IDS, "woman"), 0.0)

    def test_bootstrap_resamples_people_and_keeps_multiplicity(self):
        r = E.cluster_bootstrap(self.D4, self.IDS, reps=4000, seed=1)
        self.assertEqual((r["ci_low"], r["ci_high"]), (-1.0, 1.0))

    def test_bootstrap_is_reproducible_and_wider_with_clustering(self):
        rng = np.random.default_rng(5)
        d = np.repeat(rng.normal(size=100), 6)
        a = E.cluster_bootstrap(d, np.repeat(np.arange(100), 6), reps=2000, seed=2)
        self.assertEqual(a, E.cluster_bootstrap(d, np.repeat(np.arange(100), 6), reps=2000, seed=2))
        self.assertGreater(a["boot_se"], 2 * E.cluster_bootstrap(d, np.arange(600), reps=2000, seed=2)["boot_se"])

    def test_decision_rule(self):
        f = lambda lo, hi: E.classify_delta_brier((lo + hi) / 2, lo, hi)
        self.assertEqual(f(-.02, -.01)["primary"], "SUPERIOR_TO_ZERO")
        self.assertEqual(f(.01, .02)["primary"], "WORSE_THAN_ZERO")
        for r in (f(-.02, .01), f(-.02, 0.0)):
            self.assertEqual(r["primary"], "INCONCLUSIVE")
            self.assertFalse(r["claims_equivalence"] or r["claims_at_least_delta"])

    def test_seed_disagreement_is_inconclusive(self):
        a = {"estimate": -.01, "ci_low": -.02, "ci_high": -.001}
        self.assertEqual(E.combine_seed_decisions(a, {**a, "ci_high": .001})["primary"], "INCONCLUSIVE")

    def test_failed_replicate_rule_is_strict(self):
        self.assertEqual((E.too_many_failed(25, 500), E.too_many_failed(26, 500)), (False, True))

    def test_weight_limits_must_come_from_development(self):
        with self.assertRaises(ValueError):
            E.ipcw_weights(np.array([.5, .6]), .5)


class Measures(unittest.TestCase):
    def test_c_statistic_against_direct_count(self):
        y, p = np.array([0, 1, 0, 1.]), np.array([.1, .4, .4, .8])
        self.assertAlmostEqual(M.c_statistic(y, p), 3.5 / 4)

    def test_calibration_recovers_known_values(self):
        rng = np.random.default_rng(9)
        lp = rng.normal(-1, 1, 40000)
        y = (rng.random(40000) < 1 / (1 + np.exp(-(0.3 + lp)))).astype(float)
        p = 1 / (1 + np.exp(-lp))
        self.assertAlmostEqual(M.offset_intercept(y, p)[0], 0.3, delta=0.05)
        self.assertAlmostEqual(M.calibration_corrected(y, p, E)["slope"], 1.0, delta=0.05)

    def test_log_loss_is_not_clipped(self):
        self.assertTrue(np.isinf(M.log_loss([1.], [0.])[0]))


if __name__ == "__main__":
    unittest.main()
