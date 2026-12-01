"""End-to-end run on ARTIFICIAL data: cohort, pairs, partition, imputation, M1 and M2, paired estimand, bootstrap.

Usage:  python demo/run_demo.py            (a few seconds; 20 imputations, as in the study)
        python demo/run_demo.py --quick    (smaller settings; a software check only)
Output: demo/output/synthetic_demo.json and .png, both labelled SYNTHETIC. No SWAN file is read or written.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

from lhp import design as D, evaluate as E, measures as M, spec as SP  # noqa: E402
from synthetic import make_long  # noqa: E402

BANNER = "SYNTHETIC DATA - NOT A SWAN RESULT - MAGNITUDES ARE ARBITRARY"


def run(n_people=600, m=SP.MICE_M, n_iter=SP.MICE_ITER, reps=SP.BOOT_REPS, reps2=500, seed=7) -> dict:
    pairs = D.build_pairs(D.build_index_frame(make_long(n_people, seed=seed)))
    part = D.participant_split(pairs["person_id"])
    out = {"label": BANNER, "endpoints": {}}
    for endpoint in ("B",):
        pop = D.analysis_population(pairs, endpoint)
        dev, ev = pop[part[pop.index] == "development"], pop[part[pop.index] == "evaluation"]
        proc = E.fit_procedure(dev, endpoint, m=m, n_iter=n_iter)
        if proc["fit_failed"]:
            out["endpoints"][endpoint] = {"status": f"failed: {proc['failure_stage']}: {proc['failure_reason']}"}
            continue
        pred = E.predict_procedure(proc, ev)
        diff = E.paired_loss_difference(pred["y"], pred["p_M1"], pred["p_M2"])
        r = E.primary_decision(diff, pred["person_id"], reps=reps)
        res = {"status": "ok", "evaluation_people": int(pred["person_id"].nunique()), "evaluation_pairs": len(pred),
               "terms_M1": len(proc["fits"]["M1"][0]["names"]), "terms_M2": len(proc["fits"]["M2"][0]["names"]),
               "brier_M1": float(((pred["p_M1"] - pred["y"]) ** 2).mean()), "brier_M2": float(((pred["p_M2"] - pred["y"]) ** 2).mean()),
               "delta_brier": r["estimate"], "ci95": [r["ci_low"], r["ci_high"]], "decision": r["primary"]}
        if endpoint == "B":
            s = M.secondary_measures(pred["y"], pred["p_M1"], pred["p_M2"], pred["person_id"], E, D, SP, reps2, SP.BOOT_SEED)
            res["exploratory"] = {k: s["intervals"][k]["estimate"] for k in ("c_statistic_M1", "c_statistic_M2", "calibration_slope_M1", "calibration_slope_M2")}
        out["endpoints"][endpoint] = res
    return out


def plot(out: dict, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ok = {k: v for k, v in out["endpoints"].items() if v["status"] == "ok"}
    fig, ax = plt.subplots(figsize=(7, 2.4))
    for i, (k, v) in enumerate(ok.items()):
        ax.plot(v["ci95"], [i, i], color="#b45309")
        ax.plot(v["delta_brier"], i, "D", color="#b45309")
    ax.axvline(0, color="grey", lw=0.8)
    ax.set(yticks=range(len(ok)), yticklabels=list(ok), ylim=(-0.6, len(ok) - 0.4), xlabel="Brier(M2) - Brier(M1)")
    ax.set_title(BANNER, fontsize=9, color="#b45309")
    fig.tight_layout()
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    res = run(250, 3, 4, 500, 50) if ap.parse_args().quick else run()
    dest = HERE / "output"
    dest.mkdir(exist_ok=True)
    (dest / "synthetic_demo.json").write_text(json.dumps(res, indent=2))
    plot(res, dest / "synthetic_demo.png")
    print(json.dumps(res, indent=2))
    sys.exit(0 if all(v["status"] == "ok" for v in res["endpoints"].values()) else 1)
