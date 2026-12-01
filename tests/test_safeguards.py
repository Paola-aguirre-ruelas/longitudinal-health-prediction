"""Regression tests of the input safeguards. The methods named test_defect_* reproduce the defects found in candidates a53b8ed and
be7377b by independent review. Artificial data only."""
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "demo")]
from lhp import design as D, evaluate as E, guards as G, measures as M  # noqa: E402
from synthetic import make_long  # noqa: E402

LONG = make_long(300, seed=3)
PAIRS = D.build_pairs(D.build_index_frame(LONG))
PART = D.participant_split(PAIRS["person_id"])
POP = D.analysis_population(PAIRS, "B")
DEV, EV = POP[PART[POP.index] == "development"], POP[PART[POP.index] == "evaluation"]
PROC = E.fit_procedure(DEV, "B", m=2, n_iter=3)
PRED = E.predict_procedure(PROC, EV)
KW = dict(reps=2, m=2, n_iter=3)


class Separation(unittest.TestCase):
    def refused_before_drawing(self, dev, ev, message):
        with mock.patch.object(np.random, "default_rng", side_effect=AssertionError("drawn")):
            with self.assertRaisesRegex(ValueError, message):
                E.full_procedure_bootstrap(dev, ev, **KW)

    def test_defect_bootstrap_accepted_the_training_set_as_evaluation_set(self):
        self.refused_before_drawing(DEV, DEV, "used for learning")

    def test_bootstrap_refuses_one_shared_person(self):
        self.refused_before_drawing(DEV, pd.concat([EV, DEV.head(1)]), "used for learning")

    def test_bootstrap_refuses_a_shared_person_under_another_id_type(self):
        self.refused_before_drawing(DEV, EV.assign(person_id=[str(DEV["person_id"].iloc[0])] * len(EV)), "used for learning")

    def test_bootstrap_refuses_the_wrong_partition_even_when_disjoint(self):
        ids = DEV["person_id"].unique()
        a, b = DEV[DEV["person_id"].isin(ids[::2])], DEV[DEV["person_id"].isin(ids[1::2])]
        self.refused_before_drawing(a, b, "development-partition women")
        self.refused_before_drawing(EV, DEV, "evaluation-partition women")

    def test_bootstrap_refuses_resamples_empty_sets_and_ineligible_rows(self):
        self.refused_before_drawing(DEV.assign(_copy=0), EV, "original rows")
        self.refused_before_drawing(DEV, EV.head(0), "non-empty")
        self.refused_before_drawing(DEV, EV.assign(eligible=False), "ineligible")
        self.refused_before_drawing(DEV, pd.concat([EV, EV.head(1)]), "duplicated")

    def test_bootstrap_valid_input_still_runs(self):
        r = E.full_procedure_bootstrap(DEV, EV, **KW)
        self.assertEqual((r["failed_replicates"], np.isfinite(r["estimates"]).all()), (0, True))

    def test_defect_scoring_accepted_its_own_training_rows(self):
        for rows in (DEV, pd.concat([EV, DEV.tail(1)]), DEV.head(1).assign(person_id=float(DEV["person_id"].iloc[0]))):
            with self.assertRaisesRegex(ValueError, "used for learning"):
                E.predict_procedure(PROC, rows)

    def test_scoring_refuses_another_visit_of_a_training_person(self):
        one = DEV[DEV["person_id"] == DEV["person_id"].iloc[0]]
        p = E.fit_procedure(DEV.drop(index=one.index[1:]), "B", m=2, n_iter=3)
        with self.assertRaisesRegex(ValueError, "used for learning"):
            E.predict_procedure(p, one.iloc[1:])

    def test_complete_case_scoring_refuses_people_supplied_but_incomplete(self):
        p = E.fit_procedure(DEV, "B", complete_case=True)
        with self.assertRaisesRegex(ValueError, "used for learning"):
            E.predict_procedure(p, DEV)

    def test_grouped_cross_validation_still_scores_held_out_development_women(self):
        cv = E.cross_validate(DEV, m=2, n_iter=3)
        self.assertTrue(E.cv_scoreable(cv))
        self.assertEqual(set(cv["person_id"]), set(DEV["person_id"]))

    def test_observation_weights_refuse_learning_people(self):
        risk = E.at_risk_population(PAIRS)
        d, e = risk[PART[risk.index] == "development"], risk[PART[risk.index] == "evaluation"]
        obs = E.fit_observation_model(PROC, d)
        self.assertEqual(len(E.s7_weights(obs, PROC, e)["weights"]), int(e["eligible"].sum()))
        with self.assertRaisesRegex(ValueError, "used for learning"):
            E.s7_weights(obs, PROC, d)


class Alignment(unittest.TestCase):
    y, p = pd.Series([1., 0.], index=["a", "b"]), pd.Series([.9, .1], index=["a", "b"])

    def test_defect_reversed_labels_gave_spurious_differences(self):
        np.testing.assert_array_equal(E.paired_loss_difference(self.y, self.p, self.p), [0, 0])
        for args in ((self.y, self.p, self.p[::-1]), (self.y, self.p[::-1], self.p), (self.y[::-1], self.p, self.p)):
            with self.assertRaisesRegex(ValueError, "index"):
                E.paired_loss_difference(*args)

    def test_duplicated_missing_different_and_mixed_labels_are_refused(self):
        s = lambda i: [pd.Series([1., 0.], index=i), pd.Series([.9, .1], index=i), pd.Series([.8, .2], index=i)]
        for bad in (s(["a", "a"]), s([1., np.nan]), s([0, 1])[:2] + s([1, 2])[2:], [self.y, self.p, self.p.to_numpy()], [[1, 0], self.p, self.p]):
            with self.assertRaises(ValueError):
                E.paired_loss_difference(*bad)

    def test_unlabelled_arrays_are_positional(self):
        np.testing.assert_allclose(E.paired_loss_difference([1, 0], [.9, .1], [.1, .9]), [.8, .8])

    def test_defect_reordered_weights_reversed_the_sign(self):
        i = ["a", "b"]
        y, p1, p2 = pd.Series([0., 0.], index=i), pd.Series([.75 ** .5, 0.], index=i), pd.Series([.25 ** .5, .5 ** .5], index=i)
        d, w, ids = E.paired_loss_difference(y, p1, p2), pd.Series([1., 0.], index=i), pd.Series([1, 1], index=i)
        self.assertEqual(list(d.index), i)
        for f in (lambda w_: E.weighted_delta_brier(d, w_), lambda w_: E.delta_brier(d, ids, weights=w_), lambda w_: E.cluster_bootstrap(d, ids, reps=2, weights=w_)["estimate"]):
            self.assertAlmostEqual(f(w), -0.5)
            for bad in (w[::-1], w.to_numpy(), w.rename({"b": "c"})):
                with self.assertRaises(ValueError):
                    f(bad)
        self.assertAlmostEqual(E.weighted_delta_brier(d.to_numpy(), [1., 0.]), -0.5)      # explicitly positional
        self.assertAlmostEqual(E.weighted_delta_brier(d.to_numpy(), [0., 1.]), 0.5)
        self.assertIsInstance(E.paired_loss_difference([0., 0.], [.1, .1], [.2, .2]), np.ndarray)
        with self.assertRaises(ValueError):
            E.delta_brier(d.to_numpy(), ids)
        with self.assertRaises(ValueError):
            E.primary_decision(d, ids[::-1], reps=2)

    def test_defect_composite_indexes(self):
        s = lambda keys, v: pd.Series(v, index=pd.MultiIndex.from_tuples(keys, names=["person_id", "visit"]))
        good = [(1, 0), (1, 1), (2, 0)]
        y, p = s(good, [0., 1., 0.]), s(good, [.1, .9, .2])
        d = E.paired_loss_difference(y, p, p)
        self.assertTrue(d.index.equals(y.index))
        self.assertEqual(E.delta_brier(d, s(good, [1, 1, 2]), weights=s(good, [1., 2., 1.])), 0.0)
        for bad in ([(1, 0), (1, None), (2, 0)], [(1, 0), (np.nan, 1), (2, 0)], [(1, 0), (1, 0), (2, 0)], good[::-1], [(1, 0), (1, 1), (3, 0)]):
            for args in ((y, p, s(bad, p.to_numpy())), (s(bad, y.to_numpy()), p, p)):
                with self.assertRaisesRegex(ValueError, "index"):
                    E.paired_loss_difference(*args)
        for bad in ([(1, 0), (1, None), (2, 0)], [(1, 0), (1, 0), (2, 0)]):               # the same defect in every vector
            with self.assertRaisesRegex(ValueError, "duplicated or missing"):
                E.paired_loss_difference(*[s(bad, v.to_numpy()) for v in (y, p, p)])

    def test_weights_identifiers_and_secondary_measures_are_checked(self):
        d = E.paired_loss_difference(PRED["y"], PRED["p_M1"], PRED["p_M2"])
        w = pd.Series(1.0, index=PRED.index)
        E.delta_brier(d, PRED["person_id"], weights=w)
        with self.assertRaises(ValueError):
            E.delta_brier(d, PRED["person_id"], weights=w[::-1])
        with self.assertRaises(ValueError):
            E.weighted_delta_brier(pd.Series(d, index=PRED.index), w[::-1])
        for f in (M.log_loss, M.c_statistic, E.calibration):
            with self.assertRaises(ValueError):
                f(PRED["y"], PRED["p_M1"][::-1])
        with self.assertRaises(ValueError):
            M.secondary_measures(PRED["y"], PRED["p_M1"], PRED["p_M2"], PRED["person_id"][::-1], E, D, E.SP, 2, 1)


class Keys(unittest.TestCase):
    def duplicate(self):
        row = POP[POP["hist_depth"] >= 2].iloc[0]
        early = LONG[(LONG["person_id"] == row["person_id"]) & (LONG["visit"] < row["visit"]) & LONG["W"].notna() & LONG["SAADAY"].notna()]
        return early.iloc[[0]]

    def test_defect_duplicated_earlier_visit_lengthened_a_later_history(self):
        with self.assertRaisesRegex(ValueError, "duplicated person-visit"):
            D.build_index_frame(pd.concat([LONG, self.duplicate()], ignore_index=True))

    def test_duplicates_in_other_types_or_with_other_values_are_refused(self):
        d = self.duplicate()
        with self.assertRaisesRegex(ValueError, "inconsistent identifier encodings"):
            D.build_index_frame(pd.concat([LONG, d.assign(person_id=d["person_id"].astype(str))], ignore_index=True))
        for extra in (d.assign(W=1.0), d.assign(visit=d["visit"].astype(float))):
            with self.assertRaisesRegex(ValueError, "duplicated person-visit"):
                D.build_index_frame(pd.concat([LONG, extra], ignore_index=True))

    def test_adjacent_join_refuses_duplicates(self):
        f = D.build_index_frame(LONG)
        with self.assertRaisesRegex(ValueError, "duplicated person-visit"):
            D.build_pairs(pd.concat([f, f.head(1)], ignore_index=True))

    def test_missing_or_fractional_identifiers_are_refused(self):
        for bad in (np.nan, None, 1.5, True, "x", np.inf, pd.NA):
            with self.assertRaises(ValueError):
                G.canonical_ids([1, bad])
        for one in ([7], [7.0], ["7"], pd.Series([7], dtype="Int64"), pd.Series(["7"], dtype="string")):
            self.assertEqual(list(G.canonical_ids(one)), [7])

    def test_defect_alternating_integer_and_text_identifiers_split_one_person(self):
        g = LONG[LONG["person_id"] == LONG["person_id"].value_counts().index[0]].copy()
        self.assertGreater(len(g), 3)
        mixed = g.assign(person_id=[int(i) if k % 2 else str(i) for k, i in enumerate(g["person_id"])])
        f = D.build_index_frame(g)
        for call in (lambda: D.build_index_frame(mixed), lambda: D.build_pairs(f.assign(person_id=mixed["person_id"].to_numpy())),
                     lambda: D.participant_split(mixed["person_id"]), lambda: D.cv_fold(mixed["person_id"], PART),
                     lambda: E.delta_brier(np.zeros(len(g)), mixed["person_id"].to_numpy()), lambda: E.cluster_bootstrap([0., 1.], [1, "1"], reps=2),
                     lambda: M.secondary_measures([0, 1], [.1, .9], [.1, .9], [1, "1"], E, D, E.SP, 2, 1)):
            with self.assertRaisesRegex(ValueError, "inconsistent identifier encodings"):
                call()

    def test_ambiguous_encodings_are_refused(self):
        for bad in ([7, 7.0], [7, "7"], ["7", "07"], [" 7"], ["+7"], ["7.0"], [2.0 ** 53 + 2], pd.Series([7], dtype="category")):
            with self.assertRaises(ValueError):
                G.canonical_ids(bad)
        with self.assertRaisesRegex(ValueError, "numeric"):
            D.build_index_frame(LONG.assign(visit=LONG["visit"].astype(str)))

    def test_each_single_encoding_gives_the_same_history_pairs_and_partition(self):
        for kind in (float, str, "Int64"):
            q = D.build_pairs(D.build_index_frame(LONG.assign(person_id=LONG["person_id"].astype(kind))))
            part = D.participant_split(q["person_id"])
            q["person_id"] = q["person_id"].astype(int)
            a, b = (x.assign(part=s).sort_values(["person_id", "visit"])[["person_id", "visit", "hist_depth", "hist_last_W", "eligible", "event", "part"]].reset_index(drop=True)
                    for x, s in ((q, part), (PAIRS, PART)))
            pd.testing.assert_frame_equal(a, b)


if __name__ == "__main__":
    unittest.main()
