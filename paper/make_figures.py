"""All figures of the manuscript. Reads pilot/, marker_list/ and experiment/revision_*; writes figures/*.pdf.
Set PREVIEW=<folder> to also write PNG previews."""
import json, os
from collections import Counter
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(ROOT, "..", "pilot")
MARK = os.path.join(ROOT, "..", "marker_list")
EXP = os.path.join(ROOT, "..", "experiment")
OUT = os.path.join(ROOT, "figures")
PREVIEW = os.environ.get("PREVIEW")  # optional folder for PNG previews
os.makedirs(OUT, exist_ok=True)

INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
S1, S2 = "#2a78d6", "#eb6834"                                 # categorical slots 1-2
ORDINAL = ["#104281", "#1c5cab", "#2a78d6", "#5598e7", "#86b6ef"]  # most -> least accessible
COL_W = 3.45  # inches, elsarticle 5p column width

def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"), metadata={"CreationDate": None})  # no timestamp: reproducible files
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name + ".png"), dpi=220)
    plt.close(fig)


plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7.5, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})


def retention():
    R = json.load(open(os.path.join(PILOT, "author_histories.json")))
    roles = [("first", "First author"), ("corresponding", "Corresponding"), ("last", "Last author")]
    anyp, firstp, labels = [], [], []
    for key, name in roles:
        A = [r[key] for r in R if r.get(key)]
        anyp.append(100 * sum(a["w2015"] > 0 and a["w2020"] > 0 for a in A) / len(A))
        firstp.append(100 * sum(a["w2015_first"] > 0 and a["w2020_first"] > 0 for a in A) / len(A))
        labels.append(f"{name}\n(n = {len(A)})")
    fig, ax = plt.subplots(figsize=(COL_W, 1.9))
    h = 0.36
    ys = range(len(roles))
    for off, vals, c, lab in ((-h / 2, anyp, "#6f6e69", "In any position"), (h / 2, firstp, "#b9b8b2", "As first author")):
        bars = ax.barh([y + off for y in ys], vals, height=h - 0.04, color=c, label=lab)
        for b, v in zip(bars, vals):
            ax.text(v + 1.5, b.get_y() + b.get_height() / 2, f"{v:.0f}%", va="center", color=INK, fontsize=7)
    ax.set_yticks(list(ys), labels); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("Authors with papers in both 2014–16 and 2019–21 (%)", fontsize=6.8)
    ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2, fontsize=7)
    fig.tight_layout(); save(fig, "fig_retention")


def fulltext():
    A = json.load(open(os.path.join(PILOT, "fulltext_status.json")))
    tiers = [("Machine-readable (PMC OA / preprint)", {"pmc_oa", "preprint"}), ("In PMC, not OA subset", {"pmc_other"}),
             ("Other free full text", {"other_oa"}), ("Abstract only", {"abstract_only"}),
             ("No abstract in OpenAlex", {"nothing"})]
    rows = []
    for lab, first in (("All papers", False), ("First-authored", True)):
        for wl, yrs in (("2014–16", range(2014, 2017)), ("2019–21", range(2019, 2022))):
            ws = [w for a in A.values() for w in a["works"] if w["year"] in yrs and (w["first"] or not first)]
            c = Counter(w["tier"] for w in ws)
            rows.append((f"{lab}, {wl}\n(n = {len(ws)})", [100 * sum(c[t] for t in s) / len(ws) for _, s in tiers]))
    fig, ax = plt.subplots(figsize=(COL_W, 2.6))
    for i, (lab, vals) in enumerate(rows):
        left = 0
        for v, col in zip(vals, ORDINAL):
            ax.barh(i, v, left=left, height=0.62, color=col, edgecolor=SURF, linewidth=1)
            if v >= 8:
                ax.text(left + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=6.5,
                        color="white" if col in ORDINAL[:3] else INK)
            left += v
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("Share of papers (%)")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in ORDINAL]
    fig.legend(handles, [t for t, _ in tiers], frameon=False, fontsize=6.3, ncol=2,
               loc="lower center", bbox_to_anchor=(0.5, 0.0), handlelength=1.2, columnspacing=1.0)
    fig.tight_layout(rect=(0, 0.17, 1, 1)); save(fig, "fig_fulltext")


R = json.load(open(os.path.join(EXP, "revision_results.json")))
POP26 = json.load(open(os.path.join(MARK, "population_2026.json")))
S3 = "#7a7a7a"
FULL_W = 7.1


OLD, NEW, MID = "#6a4ce2", "#008a17", "#e0589a"  # word lists: original/2024, renewed/2026, 2025 (checked for colour blindness)
P15 = json.load(open(os.path.join(EXP, "practical_results.json")))
P15C = json.load(open(os.path.join(EXP, "practical_groupsize.json")))
PERIODS = ["2024", "2025 H1", "2025 H2", "2026 Q1", "2026 Q2", "2026 Q3–Q4"]
PLAB = ["2024", "2025\nJan–Jun", "2025\nJul–Dec", "2026\nJan–Mar", "2026\nApr–Jun", "2026\nfrom Jul"]


def tidy(ax, axis="y"):
    getattr(ax, f"{axis}axis").grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)


def ranges(ax, x, es, color, label, off=0.0, **kw):
    """Estimates joined by a line, with their 95% intervals."""
    b, lo, hi = (np.array([e[t] for e in es]) for t in ("b", "lo", "hi"))
    ax.errorbar(np.asarray(x) + off, b, yerr=[b - lo, hi - b], color=color, marker="o", ms=4, lw=1.7, elinewidth=0.9,
                capsize=0, label=label, **kw)
    return b


def marker_trend():
    """Listed words per 1,000 words in random PubMed abstracts that were not used to build the list."""
    V = json.load(open(os.path.join(MARK, "validation.json")))["years"]
    V = {**V, "2026": {"mwi": POP26["mwi"]}}
    years = sorted(int(y) for y in V)
    fig, ax = plt.subplots(figsize=(COL_W, 1.9))
    for seg in ([y for y in years if y <= 2022], [y for y in years if y >= 2024]):
        v = [V[str(y)]["mwi"] for y in seg]
        ax.plot(seg, v, color=OLD, lw=1.8, marker="o", ms=4)
        for y, t in zip(seg, v):
            if y in (2019, 2022, 2024, 2025, 2026):
                ax.text(y, t + 0.8, f"{t:.1f}", ha="center", fontsize=6.4, color=INK)
    ax.axvspan(2022.5, 2023.5, color=GRID, alpha=0.5, lw=0)
    ax.text(2023, 0.6, "2023 not\nsampled", ha="center", va="bottom", fontsize=6, color=INK2)
    ax.set_xticks(years); ax.set_xlim(2018.6, 2026.5); ax.set_ylim(0, 16)
    ax.set_ylabel("Listed words per 1,000 words", fontsize=6.8); tidy(ax)
    fig.tight_layout(); save(fig, "fig_marker_trend")


def groups():
    """Listed words per 1,000 words in each period: disclosing and comparison authors, four groups of pairs."""
    panels = [("2024-25", "Papers of 2024–25"), ("2026", "Papers of 2026")]
    reps = [("replication", "New sample, 2024–25"), ("replication2026", "New sample, 2026")]
    fig, axes = plt.subplots(1, 4, figsize=(FULL_W, 2.15), sharey=True)
    x = [0, 1, 2]
    for ax, (key, title) in zip(axes, panels + reps):
        main = key in ("2024-25", "2026")
        for g, c, lab in ((1, S2, "Disclosing authors"), (0, S1, "Comparison authors")):
            m = [(R["mwi_means"] if main else P15C["group_means"])[f"{key}|{g}|{w}"] for w in ("W1", "W2", "W3")]
            v, se = [e["mean"] for e in m], [1.96 * e["se"] for e in m]
            ax.errorbar(x, v, yerr=se, color=c, marker="o", ms=4, lw=1.7, elinewidth=0.9, capsize=0, label=lab)
            other = R["mwi_means"][f"{key}|{1 - g}|W3"]["mean"] if main else R[key]["mwi_means"][f"{1 - g}|W3"]
            ax.text(2.13, v[2] + (0.55 if v[2] > other else -0.55), f"{v[2]:.1f}", va="center", fontsize=6.6, color=INK)
        n = R["mwi_means"][f"{key}|1|W3"]["n"] if main else R[key]["n_pairs"]
        ax.set_title(f"{title}\n({n} pairs)", fontsize=7.3, color=INK)
        ax.set_xticks(x, ["2014–16", "2019–21", "2024–26"], fontsize=6.2); ax.set_xlim(-0.25, 2.65); tidy(ax)
    axes[0].set_ylim(0, 24); axes[0].set_ylabel("Listed words\nper 1,000 words", fontsize=6.8)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=7, ncol=2, loc="lower center", bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.08, 1, 1)); save(fig, "fig_groups")


def cohort_forest():
    """Gap on the original list by how the papers were found."""
    M = R["main"]
    rows = [("All pairs, 2024–25", M["2024-25"]["mwi"]["d_w3"], M["2024-25"]["mwi"]["n_pairs"], OLD),
            ("All pairs, 2026", M["2026"]["mwi"]["d_w3"], M["2026"]["mwi"]["n_pairs"], SURF)]
    lab = {"chatgpt_phrasing": "Found by ChatGPT wording", "other_phrasings": "Found by other wording", "pilot": "First search round",
           "ncbi": "Second search round"}
    for src in ("by_query_cohort", "by_frame_cohort"):
        for k, v in R[src].items():
            a, c = k.split("|")
            rows.append((f"{lab[a]}, {c.replace('-', '–')}", v, v["n_pairs"], OLD if c == "2024-25" else SURF))
    rows += [("New sample, 2024–25", R["replication"]["beta3"], R["replication"]["n_pairs"], OLD),
             ("New sample, 2026", R["replication2026"]["beta3"], R["replication2026"]["n_pairs"], SURF)]
    fig, ax = plt.subplots(figsize=(COL_W, 0.235 * len(rows) + 0.75))
    for i, (name, e, n, c) in enumerate(rows):
        ax.plot([e["lo"], e["hi"]], [i, i], color=OLD, lw=1.4)
        ax.plot(e["b"], i, "o", color=c, mec=OLD, mew=1.2, ms=4.4)
        ax.text(3.05, i, f"{n}", va="center", ha="right", fontsize=6.3, color=INK2)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=6.4); ax.invert_yaxis()
    ax.set_xlim(-1.3, 3.1); ax.text(3.05, -0.9, "Pairs", ha="right", fontsize=6.3, color=INK2)
    ax.set_xlabel("Gap in SD (95% interval)", fontsize=6.8); tidy(ax, "x")
    fig.tight_layout(); save(fig, "fig_forest")


def placebo():
    """The original list against 1,000 random lists of equally common words."""
    d = np.load(os.path.join(EXP, "revision_placebo_draws.npy"))
    P = R["placebo_lexicons"]
    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 1.9))
    ax = axes[0]
    ax.hist(d[:, 0], bins=40, color="#a9a8a3")
    ax.axvline(P["marker_change32"], color=OLD, lw=1.8); ax.axvline(P["content_change32"], color=INK2, lw=1.2)
    top = ax.get_ylim()[1]
    ax.text(P["marker_change32"] - 0.2, top * 0.92, "Original list", color=INK, fontsize=6.5, ha="right")
    ax.text(P["content_change32"] + 0.25, top * 0.62, "Topic words", color=INK, fontsize=6.5)
    ax.set_xlabel("Change from 2019–21 to 2024–26 (per 1,000 words)", fontsize=6.8); ax.set_ylabel("Number of random lists", fontsize=6.8)
    ax = axes[1]
    ax.hist(d[:, 2], bins=40, color="#a9a8a3")
    obs = P["beta3_2024-25"]["obs"]
    ax.axvline(obs, color=OLD, lw=1.8); ax.text(obs - 0.03, ax.get_ylim()[1] * 0.92, "Original list", color=INK, fontsize=6.5, ha="right")
    ax.set_xticks([-0.5, 0, 0.5, 1, 1.5])
    ax.set_xlabel("Gap for papers of 2024–25 (SD)", fontsize=6.8)
    for a in axes:
        tidy(a)
    fig.tight_layout(); save(fig, "fig_placebo")


def words():
    """The 15 listed words with the largest gap in 2024-25, and the same words in 2026."""
    W = pd.read_csv(os.path.join(EXP, "revision_word_shifts.csv"))
    top = W.sort_values("c2425_did", ascending=False).head(15)
    fig, ax = plt.subplots(figsize=(COL_W, 2.9))
    y = np.arange(len(top))
    ax.barh(y - 0.2, top["c2425_did"], height=0.34, color=OLD, label="Papers of 2024–25")
    ax.barh(y + 0.2, top["c2026_did"], height=0.34, color="#beb2f3", label="Papers of 2026")
    ax.set_yticks(y, top["word"], fontsize=7); ax.invert_yaxis(); ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlabel("Extra rise among disclosing authors\n(uses per 1,000 words)", fontsize=6.8); tidy(ax, "x")
    ax.legend(frameon=False, loc="lower right", fontsize=6.8)
    fig.tight_layout(); save(fig, "fig_words")


def methodology():
    """How the study works, in three steps, with a worked example for papers of 2024-25."""
    from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
    PALE1, PALE2, PALEG = "#e8f0fb", "#fdeee6", "#f3f2ee"
    fig = plt.figure(figsize=(FULL_W, 3.75))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 100); ax.set_ylim(0, 54); ax.axis("off")

    def box(x, y, w, h, lines, face, edge, size=6.9):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=face, ec=edge, lw=0.9))
        ax.text(x + w / 2, y + h / 2, lines, ha="center", va="center", fontsize=size, color=INK, linespacing=1.35)

    def step(y, t):
        ax.text(1, y, t, fontsize=8, weight="bold", color=INK, va="center")

    step(51.8, "Step 1.  Pair two papers from the same journal, published at about the same time")
    box(8, 40.6, 36, 7.6, "Disclosing author\nThe paper says AI helped with the writing", PALE2, S2)
    box(56, 40.6, 36, 7.6, "Comparison author\nThe paper contains no such statement", PALE1, S1)
    ax.add_patch(FancyArrowPatch((44.8, 44.4), (55.2, 44.4), arrowstyle="<|-|>", mutation_scale=9, color=INK2, lw=0.9))
    ax.text(50, 46.2, "matched", ha="center", fontsize=6.4, color=INK2)

    step(36.8, "Step 2.  Follow both authors back to abstracts they wrote before ChatGPT")
    cols = [(14, 23, "2014–16", "Were the two groups already\ndrifting apart?"), (42, 23, "2019–21", "Starting point"),
            (73, 23, "2024–26", "The paired papers")]
    for x, w, yr, note in cols:
        box(x, 26.2, w, 7.6, f"{yr}\n{note}", PALEG, GRID, 6.6)
    ax.plot([69] * 2, [25.4, 34.4], color=INK2, lw=0.9, ls=(0, (2, 2)))
    ax.text(69, 24.0, "ChatGPT\n(Nov 2022)", ha="center", va="top", fontsize=6.0, color=INK2, linespacing=1.2)
    for x0, x1 in ((37.6, 41.4), (65.6, 72.4)):
        ax.add_patch(FancyArrowPatch((x0, 30), (x1, 30), arrowstyle="-|>", mutation_scale=8, color=INK2, lw=0.8))

    step(19.2, "Step 3.  Compare how much the listed words rose  (example: papers of 2024–25)")
    m = lambda g, w: R["mwi_means"][f"2024-25|{g}|{w}"]["mean"]
    y0 = {1: 12.9, 0: 7.6}
    for g, c, lab in ((1, S2, "Disclosing"), (0, S1, "Comparison")):
        ax.text(13, y0[g], lab, ha="right", va="center", fontsize=6.9, color=INK)
        sx = lambda v: 15 + v * 1.62
        ax.plot([sx(m(g, "W2")), sx(m(g, "W3"))], [y0[g]] * 2, color=c, lw=2.2, solid_capstyle="butt")
        ax.plot(sx(m(g, "W2")), y0[g], "o", color=SURF, mec=c, mew=1.3, ms=5); ax.plot(sx(m(g, "W3")), y0[g], "o", color=c, ms=5)
        ax.text(sx(m(g, "W2")), y0[g] + 1.7, f"{m(g, 'W2'):.1f}", ha="center", fontsize=6.4, color=INK)
        ax.text(sx(m(g, "W3")), y0[g] + 1.7, f"{m(g, 'W3'):.1f}", ha="center", fontsize=6.4, color=INK)
    ax.text(15, 3.4, "Listed words per 1,000 words, 2019–21 (open circle) to 2024–25 (filled circle)", fontsize=6.2, color=INK2, va="center")
    up1, up0 = round(m(1, "W3"), 1) - round(m(1, "W2"), 1), round(m(0, "W3"), 1) - round(m(0, "W2"), 1)
    box(60, 5.4, 36, 11.2, f"Disclosing authors: +{up1:.1f}\nComparison authors: +{up0:.1f}\nGap = {up1:.1f} − {up0:.1f} = "
        f"{up1 - up0:.1f}\n(listed words per 1,000 words)", SURF, INK2, 7.0)
    save(fig, "fig_method")


def descriptor():
    """The data at a glance: selection steps, years, wording searched for, earlier abstracts, AI tools, purposes."""
    import sys
    sys.path.insert(0, EXP)
    from coding import code
    G1, G2, G3 = "#5f5e5a", "#9b9a94", "#d2d1cb"  # neutral greys: orange and blue are kept for the two author groups
    P = pd.read_csv(os.path.join(EXP, "revision_pairs.csv"), index_col=0)
    P = P[~P.fp & ~P.dup_ctrl & ~P.ctrl_discloses]
    D = json.load(open(os.path.join(EXP, "disclosers.json")))["papers"]
    main_disc = [D[i]["disclosure"] for i in P["paper_index"]]
    reps = []
    for suf, off, tag in (("", 10000, "New, 2024–25"), ("2026", 20000, "New, 2026")):
        f = os.path.join(EXP, f"replication{suf}_units.json")
        mf = os.path.join(EXP, f"revision_replication{suf}_metrics.csv")
        if os.path.exists(f) and os.path.exists(mf):
            keep = set(pd.read_csv(mf, usecols=["pair"])["pair"])
            for k, p in enumerate(json.load(open(f))):
                if off + k in keep:
                    reps.append({"tag": tag, "year": int(p["disc"]["year"]), "query": p["disc"]["query"],
                                 "disclosure": p["disc"]["disclosure"]})
    Rp = pd.DataFrame(reps)
    M = pd.read_csv(os.path.join(EXP, "revision_metrics.csv"), usecols=["author", "group", "wave"])

    fig, axs = plt.subplots(2, 3, figsize=(FULL_W, 3.9), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.04, h_pad=0.06, wspace=0.06, hspace=0.08)
    FS = 6.2

    def style(ax, title, axis="x"):
        ax.set_title(title, loc="left", fontsize=7.2, color=INK, weight="bold", pad=4)
        ax.tick_params(labelsize=FS, length=2)
        getattr(ax, f"{axis}axis").grid(True, color=GRID, lw=0.5)
        ax.set_axisbelow(True)

    def hbars(ax, labels, vals, color, fmt, xmax):
        y = np.arange(len(vals))
        ax.barh(y, vals, color=color, height=0.66)
        for i, v in enumerate(vals):
            ax.text(v + xmax * 0.02, i, fmt(v), va="center", fontsize=FS, color=INK)
        ax.set_yticks(y, labels); ax.invert_yaxis(); ax.set_xlim(0, xmax)
        ax.tick_params(axis="y", length=0)

    # (a) sample flow
    cf, F = R["collection_flow"], R["flow"]
    steps = [("Papers found", cf["pool"]), ("Full texts checked", cf["screened"]), ("AI statement found", cf["detected"]),
             ("Old abstracts exist", cf["eligible"]), ("Partner found", cf["matched"]), ("Pairs analysed", F["analysis_pairs"])]
    hbars(axs[0, 0], [s for s, _ in steps], [v for _, v in steps], G2, lambda v: f"{v:,}", cf["pool"] * 1.3)
    axs[0, 0].set_xticks([]); style(axs[0, 0], "(a) Main sample, step by step")

    # (b) pairs by year
    ax = axs[0, 1]
    yrs = [2024, 2025, 2026]
    mv = np.array([(P["year"] == y).sum() for y in yrs])
    rv = np.array([(Rp["year"] == y).sum() if len(Rp) else 0 for y in yrs])
    x = np.arange(3)
    ax.bar(x, mv, width=0.62, color=G1, label="Main sample")
    ax.bar(x, rv, width=0.62, bottom=mv + 4, color=G3, label="New samples")
    for i in range(3):
        ax.text(i, mv[i] + rv[i] + 14, f"{mv[i] + rv[i]}", ha="center", fontsize=FS, color=INK)
    ax.set_xticks(x, [str(y) for y in yrs]); ax.set_ylim(0, (mv + rv).max() * 1.22)
    ax.legend(frameon=False, fontsize=FS, loc="upper left", handlelength=1, borderaxespad=0.2)
    style(ax, "(b) Pairs by year of the paper", "y")

    # (c) search phrasing
    ax = axs[0, 2]
    Q = [("chatgpt_language", "ChatGPT", G1), ("elsevier_template", "Elsevier sentence", G2), ("genai_generic", "Generative AI", G3)]
    rows = [("Main 2024–25", P[P.cohort == "2024-25"]["query"]), ("Main 2026", P[P.cohort == "2026"]["query"])]
    if len(Rp):
        rows += [(t, Rp[Rp.tag == t]["query"]) for t in ("New, 2024–25", "New, 2026")]
    for i, (_, qs) in enumerate(rows):
        left = 0
        for key, name, c in Q:
            sh = 100 * (qs == key).mean()
            ax.barh(i, sh, left=left, color=c, height=0.66, edgecolor=SURF, lw=0.8, label=name if i == 0 else None)
            if sh >= 14:
                ax.text(left + sh / 2, i, f"{sh:.0f}", ha="center", va="center", fontsize=FS - 0.3, color=INK if c == G3 else "white")
            left += sh
    ax.set_yticks(range(len(rows)), [r for r, _ in rows]); ax.invert_yaxis(); ax.set_xlim(0, 100)
    ax.set_xticks([0, 50, 100]); ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, fontsize=FS - 0.6, ncol=3, loc="upper left", bbox_to_anchor=(-0.3, -0.1),
              handlelength=0.9, columnspacing=0.7, borderaxespad=0)
    style(ax, "(c) Wording searched for (%)")

    # (d) baseline abstracts per author
    ax = axs[1, 0]
    n = M[M.wave != "W3"].groupby(["group", "author"]).size()
    bins = np.arange(0, 104, 5)
    for g, c, name in ((1, S2, "Disclosing"), (0, S1, "Comparison")):
        ax.hist(n.xs(g).clip(upper=100), bins=bins, histtype="step", lw=1.3, color=c,
                label=f"{name}, median {int(np.median(n.xs(g)))}")
    ax.set_xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100+"])
    ax.set_ylim(0, 104)
    ax.legend(frameon=False, fontsize=FS, loc="upper right", handlelength=1.2, borderaxespad=0.2)
    style(ax, "(d) Older abstracts per author", "y"); ax.set_ylabel("Authors", fontsize=FS)

    # (e) tools, (f) purposes
    allc = [code(t) for t in main_disc + (list(Rp["disclosure"]) if len(Rp) else [])]
    tools = Counter(t for c in allc for t in c["tools"]).most_common(6)
    purp = Counter(p for c in allc for p in c["purposes"]).most_common(4)
    names = {"polishing": "Style, clarity", "grammar": "Grammar", "drafting/structuring": "Drafting",
             "translation": "Translation", "Unspecified": "Not named"}
    for ax, items, title in ((axs[1, 1], tools, "(e) AI tool named (%)"),
                             (axs[1, 2], purp, "(f) What AI was used for (%)")):
        hbars(ax, [names.get(k, k) for k, _ in items], [100 * v / len(allc) for _, v in items], S2,
              lambda v: f"{v:.0f}", 115)
        ax.set_xticks([0, 50, 100]); style(ax, title)
    save(fig, "fig_data")


def decay():
    """The gap by publication period: original list, renewed list, and vocabulary variety, which needs no list."""
    I = json.load(open(os.path.join(EXP, "impact_results.json")))["decay"]["periods"]
    G = P15["gaps"]
    fig, ax = plt.subplots(figsize=(COL_W, 2.55))
    x = np.arange(6)
    ax.axhline(0, color=INK2, lw=0.8)
    ranges(ax, x, [I[n]["mtld"] for n in PERIODS], "#8c8b86", "Vocabulary variety (needs no list)", 0.09)
    ranges(ax, x, [G["original"]["sd"][n] for n in PERIODS], OLD, "Original list (2024–25 words)", -0.09)
    ranges(ax, x, [G["renewed"]["sd"][n] for n in PERIODS], NEW, "Renewed list (2025–26 words)", 0.0)
    ax.set_xticks(x, [f"{l}\nn={I[n]['n_pairs']}" for l, n in zip(PLAB, PERIODS)], fontsize=5.8)
    ax.set_ylim(-1.0, 3.7); ax.set_ylabel("Gap between the groups (SD)", fontsize=6.8); tidy(ax)
    h, l = ax.get_legend_handles_labels(); o = [1, 2, 0]
    ax.legend([h[i] for i in o], [l[i] for i in o], frameon=False, fontsize=6.0, loc="upper right", handlelength=1.6, borderaxespad=0.1)
    fig.tight_layout(); save(fig, "fig_decay")


def shelf():
    """(a) Lists built from the words of one year, tested on papers of six periods. (b) Renewing against never renewing."""
    G, RT = P15["gaps"], P15["routine"]
    fig, axes = plt.subplots(1, 2, figsize=(FULL_W, 2.6), gridspec_kw={"width_ratios": [1.45, 1]}, sharey=True)
    ax = axes[0]; x = np.arange(6); ax.axhline(0, color=INK2, lw=0.8)
    ends = {}
    for v, c, lab, off in (("V2024", OLD, "2024 list", -0.09), ("V2025", MID, "2025 list", 0.0), ("V2026a", NEW, "Early-2026 list", 0.09)):
        ends[v] = ranges(ax, x, [G[v]["sd"][n] for n in PERIODS], c, f"{lab}", off)[-1]
    for v, lab, dy in (("V2024", "2024 list", 0), ("V2025", "2025 list", 0.13), ("V2026a", "Early-2026 list", -0.13)):
        ax.text(5.25, ends[v] + dy, lab, fontsize=6.5, va="center", color=INK)
    ax.set_xticks(x, PLAB, fontsize=6.0); ax.set_xlim(-0.35, 6.55); ax.set_ylim(-0.75, 2.4)
    ax.set_ylabel("Gap between the groups (SD)", fontsize=6.8); ax.set_xlabel("When the tested papers were published", fontsize=6.8)
    ax.set_title("(a) Each list holds the new AI words of one year", loc="left", fontsize=7.4, color=INK, weight="bold"); tidy(ax)
    ax = axes[1]; x = np.arange(3); ax.axhline(0, color=INK2, lw=0.8)
    seg = ["2025", "Jan-11 May 2026", "after 11 May 2026"]
    for k, c, lab, off in (("renewed on schedule", NEW, "List renewed on schedule", 0.06), ("never renewed", OLD, "2024 list, never renewed", -0.06)):
        b = ranges(ax, x, [RT[k][s] for s in seg], c, lab, off)
        for i in (1, 2):
            ax.text(i + off + 0.09 * np.sign(off), b[i] + (0.12 if off > 0 else -0.1), f"{b[i]:.2f}".replace("-", "−"), fontsize=6.4,
                    color=INK, va="center", ha="left" if off > 0 else "right")
    ax.set_xticks(x, [f"{l}\nn={RT['never renewed'][s]['n_pairs']}" for l, s in zip(["2025", "Jan to\n11 May 2026", "After\n11 May 2026"], seg)], fontsize=6.0)
    ax.set_xlim(-0.45, 2.5); ax.set_xlabel("When the tested papers were published", fontsize=6.8)
    ax.set_title("(b) Renewing the list keeps it working", loc="left", fontsize=7.4, color=INK, weight="bold"); tidy(ax)
    ax.legend(frameon=False, fontsize=6.3, loc="upper right", handlelength=1.6, borderaxespad=0.1)
    fig.tight_layout(); save(fig, "fig_shelf")


def screen():
    """What a list can do with one paper and with many papers."""
    S, G = P15["screening"], P15C["share_right"]
    rows = [("Original list,\npapers of 2024–25", S["original list, cut-off set on 2024-25 | 2024-25 | 10%"]),
            ("Original list,\npapers of 2026", S["original list, cut-off set on 2024-25 | 2026 | 10%"]),
            ("Renewed list,\npapers of 2026", S["renewed list, cut-off set on 2026 | 2026 | 10%"])]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(FULL_W, 2.5), gridspec_kw={"width_ratios": [1.1, 1]}); x = np.arange(3)
    for g, c, lab, off in (("disclosing", S2, "Papers that disclose AI help", -0.19), ("comparison", S1, "Papers with no disclosure", 0.19)):
        v = np.array([r[f"flagged_{g}"] for _, r in rows]); ci = np.array([r[f"ci_{g}"] for _, r in rows])
        ax.bar(x + off, v, width=0.34, color=c, label=lab)
        ax.errorbar(x + off, v, yerr=[v - np.minimum(ci[:, 0], v), np.maximum(ci[:, 1], v) - v], fmt="none", ecolor=INK2, elinewidth=0.9)
        for i, t in enumerate(v):
            ax.text(i + off, max(ci[i, 1], t) + 1.2, f"{t:.0f}%", ha="center", fontsize=6.8, color=INK)
    ax.set_xticks(x, [l for l, _ in rows], fontsize=6.4); ax.set_ylim(0, 62); ax.set_ylabel("Papers flagged (%)", fontsize=6.8); tidy(ax)
    ax.legend(frameon=False, fontsize=6.4, loc="upper right", borderaxespad=0.1)
    ax.set_title("(a) One paper: most AI help is missed", fontsize=7.3, loc="left", fontweight="bold", color=INK)
    n = P15C["sizes"]; k = np.arange(len(n))
    for key, c, lab in (("renewed|2026", NEW, "Renewed list, papers of 2026"), ("original|2024-25", OLD, "Original list, papers of 2024–25")):
        bx.plot(k, [100 * G[key][str(t)] for t in n], color=c, lw=1.7, marker="o", ms=4, label=lab)
    bx.plot(k, [100 * G["original|2026"][str(t)] for t in n], color=OLD, ls=(0, (3, 2)), lw=1.7, marker="o", ms=4, mfc=SURF)
    bx.text(k[-1], 52.5, "Original list, papers of 2026: a coin toss", ha="right", fontsize=6.4, color=INK)
    bx.set_xticks(k, [str(t) for t in n], fontsize=6.4); bx.set_ylim(40, 104); tidy(bx)
    bx.set_xlabel("Papers in each group", fontsize=6.8); bx.set_ylabel("Comparisons that point\nthe right way (%)", fontsize=6.8)
    bx.legend(frameon=False, fontsize=6.4, loc="center right", bbox_to_anchor=(1.0, 0.45), borderaxespad=0.1)
    bx.set_title("(b) Many papers: a current list works", fontsize=7.3, loc="left", fontweight="bold", color=INK)
    fig.tight_layout(w_pad=2.0); save(fig, "fig_screen")


def prevalence():
    """Excess share of random PubMed abstracts with at least one rare listed word: an old list and newly rising words."""
    S = json.load(open(os.path.join(EXP, "extensions_results.json")))["study2_forward"]
    yrs, labs = ["2024", "2025", "2026a", "2026b"], ["2024", "2025", "2026\nJan–May", "2026\nMay–Sep"]
    fig, ax = plt.subplots(figsize=(COL_W, 2.15))
    ax.axvspan(2.5, 3.45, color=GRID, alpha=0.5, lw=0)
    ax.text(2.98, 10.6, "later than all\ndata used to\npick the words", fontsize=5.7, color=INK, ha="center", va="center")
    for k, lab, c, dy in (("frozen", "Original list", OLD, 1.5), ("forward", "Words that rose from 2025 to early 2026", NEW, -1.5)):
        e = [S[k]["excess"][y] for y in yrs]
        v = [100 * z["excess"] for z in e]
        ax.errorbar(range(4), v, yerr=[[100 * (z["excess"] - z["lo"]) for z in e], [100 * (z["hi"] - z["excess"]) for z in e]],
                    color=c, marker="o", ms=4, lw=1.7, elinewidth=0.9, capsize=0, label=lab)
        for i, val in enumerate(v):
            ax.text(i + (0.16 if dy < 0 and i < 3 else -0.03), val + (dy if i < 3 else -dy), f"{val:.0f}%", fontsize=6.4, color=INK, va="center", ha="center")
    ax.set_xticks(range(4), labs, fontsize=6.3); ax.set_xlim(-0.35, 3.45); ax.set_ylim(-1.5, 41)
    ax.set_ylabel("Extra abstracts with a\nlisted word (%)", fontsize=6.8); tidy(ax)
    ax.legend(frameon=False, fontsize=6.2, loc="upper left", borderaxespad=0.1)
    fig.tight_layout(); save(fig, "fig_prevalence")


MAKERS = [retention, marker_trend, groups, cohort_forest, placebo, words, methodology, descriptor, decay, shelf, screen, prevalence]

if __name__ == "__main__":
    import sys
    for f in MAKERS:
        if len(sys.argv) < 2 or f.__name__ in sys.argv[1:]:
            f()
