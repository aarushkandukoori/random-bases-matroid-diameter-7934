"""Toy illustration on synthetic data. How far apart are uniformly random bases
of a small matroid, compared with the diameter of its basis-exchange graph?

Inspired by Goswami et al., The Power of Sampling for Finding Far-Apart Bases in
Matroids (arXiv:2611.27934). This script enumerates tiny matroids by brute force
and computes exact quantities. It does not implement any algorithm from that
paper and makes no claim about it. All instance choices, k values, trial counts
and thresholds below are this toy's own.

All computation uses only the Python standard library. The figure is drawn with
matplotlib when it is installed, otherwise with the built-in PNG writer in
tinyplot.py. results.json does not depend on which renderer is used.

Run from the repo root:  python3 src/run_demo.py
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matroids as mt  # noqa: E402

SEED = 7
KS = [2, 3, 4, 6, 8, 12, 16, 24, 32]   # numbers of sampled bases (toy choice)
TRIALS = 400                            # sampling trials per k per instance
LARGE = 900                             # k sweep only on instances with this many bases
OUT = "results"
SUPTITLE = ("Toy illustration on synthetic data. Random bases vs diameter "
            "in small matroids")


def build_instances(rng):
    """Fixed list of small graphs plus seeded random graphs, and uniform matroids."""
    graphs = [
        ("cycle C8", *mt.cycle(8)),
        ("wheel W6", *mt.wheel(6)),
        ("ladder 2x4", *mt.ladder(4)),
        ("cube Q3", *mt.cube()),
        ("K6", *mt.complete(6)),
        ("K3,4", *mt.complete_bipartite(3, 4)),
        ("Petersen", *mt.petersen()),
        ("theta 3x3", *mt.theta(3, 3)),
        ("necklace 3xC4", *mt.necklace(3, 4)),
        ("dumbbell K4-K4", *mt.dumbbell()),
        ("doubled path P6", *mt.doubled_path(6)),
    ]
    rand = mt.random_graphs(rng, count=4, n=8, p=0.45, m_lo=10, m_hi=15)
    graphs += [(f"random G{i + 1}", n, e) for i, (n, e) in enumerate(rand)]
    uniforms = [(2, 6), (3, 6), (3, 9), (4, 10), (5, 10), (2, 12), (6, 12), (3, 14), (7, 14)]
    return graphs, uniforms


def k_sweep(masks, r, diam, rng):
    """Mean over trials of the closest-pair distance among k independent uniform
    bases, divided by the diameter. Sampling is with replacement, so a repeated
    basis counts as distance 0. The diameter is only an upper bound on the best
    possible k-set, so this curve is descriptive, not an approximation ratio.
    """
    nb = len(masks)
    out = []
    for k in KS:
        total = 0
        for _ in range(TRIALS):
            sel = [masks[rng.randrange(nb)] for _ in range(k)]
            total += mt.closest_pair(sel, r)
        out.append(total / TRIALS / diam)
    return out


# ------------------------------------------------------------------ figures
def figure_matplotlib(plt, rows, large, curves, mean_curve, worst, path):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.5, 4.6), dpi=120)
    for kind, mk, fc in [("graphic", "o", "white"), ("uniform", "s", "black")]:
        sel = [x for x in rows if x["kind"] == kind]
        a1.scatter([x["nb"] for x in sel], [x["ratio"] for x in sel], marker=mk,
                   facecolors=fc, edgecolors="black", s=28, label=f"{kind} matroids")
    a1.annotate(worst["name"], (worst["nb"], worst["ratio"]), textcoords="offset points",
                xytext=(5, -12), fontsize=7)
    a1.set_xscale("log")
    a1.set_ylim(0, 1.05)
    a1.set_xlabel("number of bases (log scale)", fontsize=8)
    a1.set_ylabel("E[d(B, B')] / diameter (exact)", fontsize=8)
    a1.set_title("Two independent uniform bases", fontsize=9)
    a1.legend(fontsize=7, loc="lower right")

    seen = set()
    for x, c in zip(large, curves):
        ls = "-" if x["kind"] == "graphic" else "--"
        lab = None if x["kind"] in seen else f"{x['kind']} instance"
        seen.add(x["kind"])
        a2.plot(KS, c, color="0.55", lw=0.9, ls=ls, label=lab)
    a2.plot(KS, mean_curve, color="black", lw=2, marker="o", ms=3, label="mean")
    a2.set_xscale("log", base=2)
    a2.set_ylim(0, 1.05)
    a2.set_xlabel("k, number of sampled bases (log scale)", fontsize=8)
    a2.set_ylabel("E[closest-pair distance] / diameter", fontsize=8)
    a2.set_title(f"k random bases ({len(large)} instances, >= {LARGE} bases)", fontsize=9)
    a2.legend(fontsize=7, loc="lower left")

    fig.suptitle(SUPTITLE, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def figure_builtin(rows, large, curves, mean_curve, worst, path):
    import tinyplot as tp

    cv = tp.Canvas(1000, 600)
    cv.text(500, 12, SUPTITLE, scale=2 if len(SUPTITLE) * 12 <= 980 else 1, align="center")
    yt = [(i / 4, f"{i / 4:.2f}") for i in range(5)]

    # Left panel: exact E[d] / diameter versus number of bases.
    nbs = [x["nb"] for x in rows]
    lo = 10 ** math.floor(math.log10(min(nbs)))
    hi = 10 ** math.ceil(math.log10(max(nbs)))
    if hi == lo:
        hi = lo * 10
    a1 = tp.Axes(cv, (80, 70, 470, 520), (lo, hi), (0, 1.05), xlog=True)
    xt, v = [], lo
    while v <= hi:
        xt.append((v, str(v)))
        v *= 10
    a1.frame(xt, yt, "number of bases (log scale)", "E[d(B, B')] / diameter (exact)",
             "Two independent uniform bases")
    for x in rows:
        graphic = x["kind"] == "graphic"
        a1.point(x["nb"], x["ratio"], "o" if graphic else "s", filled=not graphic)
    px, py = a1.to_px(worst["nb"], worst["ratio"])
    cv.text(px + 7, py + 6, worst["name"])
    a1.legend([("marker", ("o", False), "graphic matroids"),
               ("marker", ("s", True), "uniform matroids")], "lr")

    # Right panel: k sweep curves.
    a2 = tp.Axes(cv, (580, 70, 970, 520), (KS[0] / 1.25, KS[-1] * 1.25), (0, 1.05),
                 xlog=True)
    a2.frame([(k, str(k)) for k in KS if k & (k - 1) == 0], yt,
             "k, number of sampled bases (log scale)",
             "E[closest-pair distance] / diameter",
             f"k random bases ({len(large)} instances, >= {LARGE} bases)")
    entries, seen = [], set()
    for x, c in zip(large, curves):
        dash = None if x["kind"] == "graphic" else (6, 4)
        a2.plot(KS, c, width=1, g=140, dash=dash)
        if x["kind"] not in seen:
            seen.add(x["kind"])
            entries.append(("line", (1, 140, dash, None), f"{x['kind']} instance"))
    a2.plot(KS, mean_curve, width=3, g=0, marker="o")
    entries.append(("line", (3, 0, None, "o"), "mean"))
    a2.legend(entries, "ll")
    cv.save(path)


def save_figure(rows, large, curves, mean_curve, worst, path):
    """Use matplotlib if it imports cleanly, otherwise the stdlib PNG writer."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        plt = None
    if plt is not None:
        figure_matplotlib(plt, rows, large, curves, mean_curve, worst, path)
        return "matplotlib"
    figure_builtin(rows, large, curves, mean_curve, worst, path)
    return "built-in PNG writer (matplotlib not available)"


# --------------------------------------------------------------------- main
def main():
    rng = random.Random(SEED)
    graphs, uniforms = build_instances(rng)
    rows, check_err = [], 0.0

    # Graphic matroids: exact diameter and exact E[d] for two uniform spanning trees.
    for name, n, edges in graphs:
        masks = mt.graphic_bases(n, edges)
        r = n - 1
        diam, ed = mt.pair_stats(masks, r)
        # Independent check 1: edge marginals from enumeration vs Kirchhoff.
        p_enum = mt.edge_marginals(masks, len(edges))
        p_kir = mt.kirchhoff_marginals(n, edges)
        check_err = max(check_err, max(abs(a - b) for a, b in zip(p_enum, p_kir)))
        # Independent check 2: E[d] = r - sum_e p_e^2 for two independent samples.
        check_err = max(check_err, abs(ed - (r - sum(p * p for p in p_kir))))
        rows.append(dict(name=name, kind="graphic", nb=len(masks), r=r, diam=diam,
                         ed=ed, masks=masks))

    # Uniform matroids: check against closed forms r(m-r)/m and min(r, m-r).
    for r, m in uniforms:
        masks = mt.uniform_bases(r, m)
        diam, ed = mt.pair_stats(masks, r)
        check_err = max(check_err, abs(ed - r * (m - r) / m), abs(diam - min(r, m - r)))
        rows.append(dict(name=f"U({r},{m})", kind="uniform", nb=len(masks), r=r,
                         diam=diam, ed=ed, masks=masks))

    for x in rows:
        x["ratio"] = x["ed"] / x["diam"]

    # k sweep on the larger instances only (tiny ones collide too often).
    srng = random.Random(SEED + 1)
    large = [x for x in rows if x["nb"] >= LARGE]
    if not large:
        raise SystemExit(f"no instance has >= {LARGE} bases")
    curves = [k_sweep(x["masks"], x["r"], x["diam"], srng) for x in large]
    mean_curve = [sum(c[i] for c in curves) / len(curves) for i in range(len(KS))]

    # ---------------------------------------------------------------- print
    print("Toy illustration on synthetic data (exact brute-force enumeration)")
    print(f"{'instance':<17}{'bases':>7}{'rank':>6}{'diam':>6}{'E[d]':>8}{'ratio':>8}")
    for x in rows:
        print(f"{x['name']:<17}{x['nb']:>7}{x['r']:>6}{x['diam']:>6}"
              f"{x['ed']:>8.3f}{x['ratio']:>8.3f}")
    print(f"max consistency-check error: {check_err:.2e}")
    print(f"k sweep over {len(large)} instances with >= {LARGE} bases "
          f"(mean closest-pair distance / diameter):")
    for k, v in zip(KS, mean_curve):
        print(f"  k={k:>2}: {v:.3f}")

    # ---------------------------------------------------------------- json
    gr = [x for x in rows if x["kind"] == "graphic"]
    un = [x for x in rows if x["kind"] == "uniform"]
    worst = min(gr, key=lambda x: x["ratio"])
    kv = dict(zip(KS, mean_curve))
    res = {
        "n_matroids": len(rows),
        "n_large": len(large),
        "min_ratio_graphic": round(worst["ratio"], 4),
        "mean_ratio_graphic": round(sum(x["ratio"] for x in gr) / len(gr), 4),
        "min_ratio_uniform": round(min(x["ratio"] for x in un), 4),
        "worst_graphic": worst["name"],
        "max_check_err": float(f"{check_err:.2e}"),
    }
    for k in (2, 4, 8, 16, 32):
        res[f"k{k}"] = round(float(kv[k]), 4)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(res, f, indent=2)

    # -------------------------------------------------------------- figure
    backend = save_figure(rows, large, curves, mean_curve, worst,
                          os.path.join(OUT, "figure.png"))
    print(f"wrote {OUT}/results.json and {OUT}/figure.png (figure via {backend})")


if __name__ == "__main__":
    main()
