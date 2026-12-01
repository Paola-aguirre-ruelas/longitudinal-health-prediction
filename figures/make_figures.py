"""Draws the three scientific figures. Figures 2 and 3 read ONLY results/authorised/*.csv; nothing is computed
beyond parsing the released text. Usage: python figures/make_figures.py"""
import csv
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
A = HERE.parent / "results" / "authorised"
INK, GREY, BLUE, ORANGE = "#1f2937", "#6b7280", "#0b5cad", "#c2410c"
plt.rcParams.update({"font.size": 9, "font.family": "DejaVu Sans", "svg.hashsalt": "lhp", "svg.fonttype": "none", "axes.edgecolor": GREY,
                     "text.color": INK, "axes.labelcolor": INK, "axes.spines.top": False, "axes.spines.right": False})


def rows(name):
    with (A / name).open(newline="") as fh:
        return list(csv.DictReader(fh))


def save(fig, name):
    fig.savefig(HERE / f"{name}.svg", metadata={"Date": None})
    fig.savefig(HERE / f"{name}.png", dpi=170)
    plt.close(fig)


def design():
    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.set(xlim=(0, 100), ylim=(0, 60))
    ax.axis("off")

    def box(x, y, w, h, text, fc="#f3f4f6", ec=GREY, **kw):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1", fc=fc, ec=ec, lw=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", **kw)

    def arrow(a, b, color=GREY):
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2))

    ax.text(1, 58, "Prediction task (one visit pair)", weight="bold", fontsize=10.5)
    ax.plot([6, 94], [49, 49], color=GREY, lw=1, zorder=0)
    for x, s in ((8, "earlier visits"), (48, "visit t"), (88, "visit t+1")):
        ax.plot(x, 49, "o", color=INK, ms=7)
        ax.text(x, 52, s, ha="center", weight="bold")
    box(1, 38, 30, 8, "HISTORY (awakening item only)\nat least one earlier answer; latest level\nand share of answers at level 4-5", "#fff7ed", ORANGE, fontsize=8.3)
    box(35, 38, 30, 8, "CURRENT STATE\nawakening level (below 4), other sleep and\nvasomotor items, CES-D, age, BMI,\nmedication, time in study", "#eff6ff", BLUE, fontsize=7.8)
    box(70, 38, 29, 8, "OUTCOME at next adjacent visit\nlevel 4-5 (3 or more nights a week),\nrecurrences included", fontsize=8.3)
    ax.text(68, 49.7, "varies, > 14 days", ha="center", fontsize=8, color=GREY)
    box(35, 27, 30, 6, "M1: current state", "#eff6ff", BLUE, weight="bold")
    box(1, 27, 30, 6, "M2: M1 + two history terms", "#fff7ed", ORANGE, weight="bold")
    arrow((50, 37.5), (50, 33.8), BLUE)
    arrow((16, 37.5), (16, 33.8), ORANGE)
    arrow((36, 37.5), (28, 33.8), BLUE)
    box(70, 27, 29, 6, "two unpenalised logistic models,\nidentical rows, terms fixed in advance", fc="white", fontsize=8)
    ax.plot([0, 100], [23.5, 23.5], color="#d1d5db", lw=0.8)
    ax.text(1, 20.5, "Evaluation design", weight="bold", fontsize=10.5)
    r = {(x["endpoint"], x["partition"]): x for x in rows("table1_populations.csv")}
    f = lambda p: "{:,} women, {:,} pairs".format(int(r[("B (primary)", p)]["women"]), int(r[("B (primary)", p)]["pairs"]))
    box(1, 9, 24, 8, f"DEVELOPMENT women\n{f('development')}*\nimputation and models learned here", fontsize=8)
    box(1, 0.6, 24, 6, f"EVALUATION women\n{f('evaluation')}*", fontsize=8)
    box(33, 9, 19, 8, "frozen procedure\n20 imputations, 20 M1\nand 20 M2 fits", fontsize=8)
    box(33, 0.6, 19, 6, "one evaluation:\nmean predicted probability", fontsize=8)
    box(60, 0.6, 18, 6, "paired difference\nBrier(M2) - Brier(M1)", "#ecfdf5", "#047857", fontsize=8.3)
    box(84, 0.6, 15, 6, "95% interval:\n10,000 resamples\nof women", "#ecfdf5", "#047857", fontsize=8)
    for a, b in (((25.6, 13), (32.4, 13)), ((42.5, 8.5), (42.5, 7.2)), ((25.6, 3.6), (32.4, 3.6)), ((52.6, 3.6), (59.4, 3.6)), ((78.6, 3.6), (83.4, 3.6))):
        arrow(a, b)
    ax.text(60, 13, "No woman is in both partitions.\n* counts rounded to the nearest 5", fontsize=8, color=GREY, va="center")
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.99)
    save(fig, "figure1_design")


def forest():
    sens = {r["analysis"].split()[0]: r for r in rows("table3_sensitivity.csv")}
    sec = rows("table4_secondary_endpoints.csv")
    groups = [("CONFIRMATORY: primary estimand (endpoint B, pair-weighted)", [("Primary", rows("table2a_primary.csv")[0])]),
              ("EXPLORATORY: endpoint B, pair-weighted, other specification", [
                  ("S1  strict prediction index", sens["S1"]), ("S6  alternative history terms", sens["S6"]),
                  ("S10  race/ethnicity adjustment (both models)", sens["S10"])]),
              ("EXPLORATORY: endpoint B, a different target", [
                  ("S7  weighted for observation", sens["S7"]), ("S8  complete cases (other rows)", sens["S8"]),
                  ("S9  each woman weighted equally", sens["S9"])]),
              ("EXPLORATORY: other endpoints, each with its own population and models", [
                  ("A  all eligible pairs", sec[0]), ("Persistence  (frequent awakenings at t)", sec[1]), ("First observed onset", sec[2])])]
    fig, ax = plt.subplots(figsize=(10, 6.1))
    y = 0
    for k, (title, items) in enumerate(groups):
        ax.text(-0.0665, y, title, weight="bold", fontsize=8.6, va="center", color=BLUE if k == 0 else INK)
        y += 1
        for label, r in items:
            lo, hi = (float(v) for v in r["ci95_text"].split(" to "))
            c, mk, ms = (BLUE, "D", 8) if k == 0 else (GREY, "o", 5)
            ax.plot([lo, hi], [y, y], color=c, lw=2.4 if k == 0 else 1.4)
            ax.plot(float(r["delta_brier"]), y, mk, color=c, ms=ms, mfc=c if k == 0 else "white")
            ax.text(-0.065, y, label, va="center")
            ax.text(0.0065, y, f"{r['delta_brier']}  ({r['ci95_text']})".replace("-", "\N{MINUS SIGN}"), va="center", fontsize=8.4)
            y += 1
        y += 0.35
    ax.axvline(0, color=INK, lw=0.9)
    ax.axvline(-0.002, color=GREY, lw=0.8, ls=":")
    ax.text(-0.0024, y - 0.15, "\N{MINUS SIGN}0.002 descriptive reference", ha="right", fontsize=7.5, color=GREY, va="center")
    ax.text(0.0065, -0.1, "\N{GREEK CAPITAL LETTER DELTA}Brier (95% interval)", weight="bold", fontsize=8.4, va="center")
    ax.set(ylim=(y + 0.4, -0.8), xlim=(-0.067, 0.024), yticks=[])
    ax.set_xticks([-0.03, -0.02, -0.01, 0], ["\N{MINUS SIGN}0.03", "\N{MINUS SIGN}0.02", "\N{MINUS SIGN}0.01", "0"])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Brier(M2) \N{MINUS SIGN} Brier(M1); negative values favour adding history")
    fig.text(0.02, 0.012, "Only the first row is confirmatory; the others are exploratory. Other intervals are unadjusted. Sizes are not comparable across targets or endpoints, and no contrast between rows\n"
             "was tested. S1 and the primary result agree at the released precision. Two further prespecified sensitivity analyses (S5, T1) are not released.", fontsize=7.4, color=GREY)
    fig.subplots_adjust(0.02, 0.15, 0.99, 0.99)
    save(fig, "figure2_forest")


def calibration():
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.7), sharey=True)
    t5 = {r["measure"]: r["estimate_and_ci95"] for r in rows("table5_discrimination_calibration.csv")}
    num = lambda s: float(re.match(r"[\d.]+", s)[0])
    for ax, model, color, name in zip(axes, ("M1", "M2"), (BLUE, ORANGE), ("current state", "current state + history")):
        R = [r for r in rows("table9_calibration_curves.csv") if r["model"] == model]
        x, o = [num(r["predicted"]) for r in R], [num(r["observed"]) for r in R]
        lo, hi = zip(*[(float(v) for v in r["band95"].split(" to ")) for r in R])
        ax.plot([0, 0.6], [0, 0.6], color=GREY, lw=0.8, ls="--")
        ax.vlines(x, lo, hi, color=color, alpha=0.35, lw=2.5)
        ax.plot(x, o, "o-", color=color, ms=3.2, lw=1)
        ax.set(title=f"{model}: {name}", xlim=(0, 0.6), ylim=(0, 0.6), xlabel="Predicted probability", aspect="equal")
        ax.text(0.585, 0.025, "\n".join(f"{k}: {t5[f'{q}, {model}']}" for k, q in (("slope", "Calibration slope"), ("intercept", "Calibration intercept"), ("O/E", "Observed/expected"))),
                ha="right", fontsize=8)
    axes[0].set_ylabel("Observed proportion (flexible curve)")
    fig.text(0.02, 0.012, "Exploratory. Primary endpoint, evaluation partition. Points: 5th to 95th percentiles of each model's predictions (released to 2 decimals). Bars: pointwise 95% bands.\n"
             "Dashed line: perfect calibration. The two models were not compared by any planned test.", fontsize=7.2, color=GREY)
    fig.subplots_adjust(0.08, 0.2, 0.98, 0.93, wspace=0.06)
    save(fig, "figure3_calibration")


if __name__ == "__main__":
    design()
    forest()
    calibration()
