"""E15 (exploratory; specified in replication_plan.md, Amendment 3, before it was run): what the finding means for people
who use word lists.
  A  lists built in different years ("vintages"), tested on papers from six publication periods
  B  a renewal routine that uses only what a user could have known when each paper appeared, against never renewing
  C  word lists printed in published papers (marker_list/published_lists.json), tested as printed
  D  screening single papers: share of disclosing and comparison papers flagged at a fixed cut-off
Light computation on data already on disk (no network). Writes practical_results.json and
../marker_list/vintage_lists.json."""
import collections, datetime as dt, gzip, json, math, os, sys

import numpy as np
from scipy.stats import norm
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics import roc_auc_score

import e10_revision as E
import e11_impact as I
from textmetrics import TOKEN

sys.path.insert(0, "../marker_list")
from m2_excess import MIN_RATIO, MIN_GAP, MIN_DOCS, load_exclusions, is_excluded  # noqa: E402
from m6_lexicon2026 import AI_TOPIC  # noqa: E402
from e13_seasonal import sampled_days  # noqa: E402

N = 187
SPLIT = dt.date(2026, 5, 11)  # last sampled day that enters V2026a
rng = np.random.default_rng(2033)
NBOOT = int(os.environ.get("NBOOT", 2000))


def study_pmids():
    """PMIDs of every recent paper of all three samples (never used to build a list)."""
    out = set()
    for f in ("discloser_units.json", "control_units.json", "replication_units.json", "replication2026_units.json"):
        for u in json.load(open(f)):
            for x in ((u["disc"], u["ctrl"]) if "disc" in u else (u,)):
                if x.get("pmid"):
                    out.add(str(x["pmid"]))
    return out


def vintages():
    """V2024, V2025 and V2026a, by one rule and without a coder (Amendment 3, A)."""
    orcids, names = load_exclusions()
    skip = study_pmids()
    df, n = collections.defaultdict(collections.Counter), collections.Counter()
    with gzip.open("../marker_list/corpus.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            y = int(r["year"])
            if y not in (2021, 2022, 2024, 2025) or int(r["pmid"]) % 2 or str(r["pmid"]) in skip or \
                    is_excluded(r, orcids, names):
                continue
            n[y] += 1
            df[y].update(set(TOKEN.findall(r["abstract"].lower())))
    day = sampled_days()
    with gzip.open("../marker_list/population_2026.jsonl.gz", "rt") as f:
        for k, line in enumerate(f):
            r = json.loads(line)
            if day[k] >= 5 or int(r["pmid"]) % 2 or str(r["pmid"]) in skip:
                continue
            n["2026a"] += 1
            df["2026a"].update(set(TOKEN.findall(r["abstract"].lower())))
    p = {y: {w: c / n[y] for w, c in df[y].items()} for y in df}
    expect = {"V2024": lambda w: p[2022].get(w, 0) + max(p[2022].get(w, 0) - p[2021].get(w, 0), 0) * 2,
              "V2025": lambda w: p[2024].get(w, 0), "V2026a": lambda w: p[2025].get(w, 0)}
    target = {"V2024": 2024, "V2025": 2025, "V2026a": "2026a"}
    out, used = {}, set()
    for v in ("V2024", "V2025", "V2026a"):
        t = target[v]
        rows = []
        for w, c in df[t].items():
            q, o = expect[v](w), p[t][w]
            if c >= MIN_DOCS and w.isalpha() and w not in AI_TOPIC and w not in used and o - q >= MIN_GAP and \
                    (q == 0 or o / q >= MIN_RATIO):
                rows.append((o - q, w))
        rows.sort(reverse=True)
        out[v] = {"n_candidates": len(rows), "words": [w for _, w in rows[:N]]}
        used |= set(out[v]["words"])
    out["n_abstracts"] = {str(k): int(v) for k, v in n.items()}
    return out


def published():
    f = "../marker_list/published_lists.json"
    return json.load(open(f)) if os.path.exists(f) else {}


def z(df, r):
    ref = ((df["sample"] == "main") & (df.group == 0) & (df.wave == "W2")).to_numpy()
    return (r - r[ref].mean()) / r[ref].std(ddof=1)


def slim(e, s):
    d = e["d_w3"]
    return {"b": d["b"], "se": d["se"], "lo": d["lo"], "hi": d["hi"], "p": d["p"], "n_pairs": int(s.pair.nunique()),
            "b1": e["d_w1"]["b"], "b1_lo": e["d_w1"]["lo"], "b1_hi": e["d_w1"]["hi"]}


def main():
    df = I.load().reset_index(drop=True)
    cv = CountVectorizer(token_pattern=TOKEN.pattern, lowercase=True)
    X = cv.fit_transform(df["text"])
    voc = cv.vocabulary_
    ntok = np.asarray(X.sum(1)).ravel()
    assert (ntok == df["n_tokens"].to_numpy()).all()

    def rate(ws):
        return 1000 * np.asarray(X[:, [voc[w] for w in ws if w in voc]].sum(1)).ravel() / ntok

    V = vintages()
    json.dump(V, open("../marker_list/vintage_lists.json", "w"), indent=1)
    frozen = json.load(open("../marker_list/marker_list_v1.json"))["words"]
    import csv
    sheet = sorted(csv.DictReader(open("../marker_list/rising2026_style_classification.csv")), key=lambda r: int(r["rank"]))
    renewed = [r["word"] for r in sheet if r["human_decision"] == "style"][:N]
    lists = {"original": frozen, "renewed": renewed, **{v: V[v]["words"] for v in ("V2024", "V2025", "V2026a")}}
    P = published()
    lists.update({k: v["words"] for k, v in P.items()})
    assert np.allclose(rate(frozen), df["mwi"].to_numpy())

    res = {"n_pairs": int(df.pair.nunique()), "lists": {}, "gaps": {}, "published": {k: {kk: vv for kk, vv in v.items()
                                                                                        if kk != "words"} for k, v in P.items()}}
    R = {}
    for k, ws in lists.items():
        R[k] = rate(ws)
        df[k + "_z"] = z(df, R[k])
        df[k + "_any"] = 100.0 * (R[k] > 0)
        res["lists"][k] = {"n_words": len(ws), "n_found": sum(w in voc for w in ws), "examples": ws[:12],
                           "overlap_original": len(set(ws) & set(frozen))}
    # A and C: gap of every list by cohort, by publication period, and its trend
    for k in lists:
        g = {}
        for unit in ("_z", "_any"):
            u = {}
            for c in ("2024-25", "2026"):
                s = df[df["cohort"] == c]
                u[c] = slim(E.fit(s, k + unit), s)
            for name, *_ in I.PERIODS:
                s = df[df["period"] == name]
                u[name] = slim(E.fit(s, k + unit), s)
            u["trend"] = I.trend_fit(df, k + unit)
            g["sd" if unit == "_z" else "share"] = u
        raw = df.assign(raw=R[k])
        g["per1000"] = {c: slim(E.fit(raw[raw.cohort == c], "raw"), raw[raw.cohort == c]) for c in ("2024-25", "2026")}
        res["gaps"][k] = g

    # B: renewal routine, using only lists that existed before each paper
    seg = df["date"].map(lambda d: None if d < dt.date(2025, 1, 1) else "V2024" if d < dt.date(2026, 1, 1) else
                         "V2025" if d <= SPLIT else "V2026a")
    r = df[seg.notna()].copy()
    r["seg"] = seg[seg.notna()]
    r["routine_z"] = np.select([r.seg == v for v in ("V2024", "V2025", "V2026a")],
                               [r[v + "_z"] for v in ("V2024", "V2025", "V2026a")])
    res["routine"] = {}
    for y, lab in (("routine_z", "renewed on schedule"), ("V2024_z", "never renewed"), ("original_z", "original")):
        o = {}
        for name, s in (("all", r), ("2026", r[r.seg != "V2024"]), ("2025", r[r.seg == "V2024"]),
                        ("Jan-11 May 2026", r[r.seg == "V2025"]), ("after 11 May 2026", r[r.seg == "V2026a"])):
            w1, w3 = (s.wave == "W1").astype(float), (s.wave == "W3").astype(float)
            x = s.assign(log_na=np.log(s.n_authors), log_nt=np.log(s.n_tokens))
            cols = ["d_w3", "d_w1", "log_na", "structured", "log_nt"]
            for v in s.seg.unique():  # each list has its own time path among comparison authors
                x[f"W1_{v}"], x[f"W3_{v}"] = w1 * (s.seg == v), w3 * (s.seg == v)
                cols += [f"W1_{v}", f"W3_{v}"]
            b, C = E.fe_fit(x, y, cols)
            se = math.sqrt(C[0, 0])
            o[name] = {"b": float(b[0]), "se": se, "lo": float(b[0] - 1.96 * se), "hi": float(b[0] + 1.96 * se),
                       "p": float(2 * norm.sf(abs(b[0] / se))), "n_pairs": int(s.pair.nunique())}
        res["routine"][lab] = o
    # difference between the routine and never renewing, on the same 2026 pairs
    s = r[r.seg != "V2024"].copy()
    s["diff"] = s["routine_z"] - s["V2024_z"]
    w1, w3 = (s.wave == "W1").astype(float), (s.wave == "W3").astype(float)
    x = s.assign(log_na=np.log(s.n_authors), log_nt=np.log(s.n_tokens))
    cols = ["d_w3", "d_w1", "log_na", "structured", "log_nt"]
    for v in s.seg.unique():
        x[f"W1_{v}"], x[f"W3_{v}"] = w1 * (s.seg == v), w3 * (s.seg == v)
        cols += [f"W1_{v}", f"W3_{v}"]
    b, C = E.fe_fit(x, "diff", cols)
    se = math.sqrt(C[0, 0])
    res["routine"]["difference_2026"] = {"b": float(b[0]), "lo": float(b[0] - 1.96 * se), "hi": float(b[0] + 1.96 * se),
                                         "p": float(2 * norm.sf(abs(b[0] / se))), "n_pairs": int(s.pair.nunique())}

    # D: screening single papers on the recent abstract alone
    w3 = df[df.wave == "W3"].copy()
    w3["row"] = w3.index
    assert (w3.groupby(["pair", "group"]).size() == 1).all()
    wide = w3.pivot(index="pair", columns="group", values="row")
    early = {k: v for k, v in w3.drop_duplicates("pair").set_index("pair")["cohort"].items()}
    P1 = {c: np.array([[wide.loc[p, 0], wide.loc[p, 1]] for p in wide.index if early[p] == c]) for c in ("2024-25", "2026")}

    def flagged(score, ref, test, q):
        """Share flagged (comparison, disclosing) in `test` pairs with a cut-off flagging 1-q of `ref` comparison papers."""
        cut = np.quantile(score[ref[:, 0]], q, method="higher")
        return cut, 100 * np.mean(score[test[:, 0]] > cut), 100 * np.mean(score[test[:, 1]] > cut)

    def boot(score, a, b, q):
        out = []
        for _ in range(NBOOT):
            ra = a[rng.integers(0, len(a), len(a))]
            rb = ra if a is b else b[rng.integers(0, len(b), len(b))]
            out.append(flagged(score, ra, rb, q)[1:])
        out = np.array(out)
        return [[float(np.percentile(out[:, j], 2.5)), float(np.percentile(out[:, j], 97.5))] for j in (0, 1)] + \
               [[float(np.percentile(out[:, 1] - out[:, 0], 2.5)), float(np.percentile(out[:, 1] - out[:, 0], 97.5))]]

    res["screening"] = {}
    for lab, k, ref_c in (("original list, cut-off set on 2024-25", "original", "2024-25"),
                          ("renewed list, cut-off set on 2026", "renewed", "2026")):
        for q in (0.90, 0.95):
            for test_c in (("2024-25", "2026") if k == "original" else ("2026",)):
                cut, fc, fd = flagged(R[k], P1[ref_c], P1[test_c], q)
                ci = boot(R[k], P1[ref_c], P1[ref_c] if test_c == ref_c else P1[test_c], q)
                res["screening"][f"{lab} | {test_c} | {round(100 * (1 - q))}%"] = {
                    "cutoff_per_1000": float(cut), "flagged_comparison": fc, "flagged_disclosing": fd,
                    "ci_comparison": ci[0], "ci_disclosing": ci[1], "ci_difference": ci[2],
                    "n_pairs": int(len(P1[test_c])), "disclosing_share_of_flagged": 100 * fd / (fd + fc)}
    res["auc"] = {}
    for k in ("original", "renewed"):
        for c in ("2024-25", "2026"):
            a = P1[c]
            y = np.r_[np.zeros(len(a)), np.ones(len(a))]
            bs = []
            for _ in range(NBOOT):
                i = rng.integers(0, len(a), len(a))
                bs.append(roc_auc_score(y, np.r_[R[k][a[i, 0]], R[k][a[i, 1]]]))
            res["auc"][f"{k} {c}"] = {"auc": float(roc_auc_score(y, np.r_[R[k][a[:, 0]], R[k][a[:, 1]]])),
                                      "lo": float(np.percentile(bs, 2.5)), "hi": float(np.percentile(bs, 97.5)),
                                      "n_pairs": int(len(a))}
    # plain-language quantities: typical length of a recent abstract, listed words in it
    res["plain"] = {"median_tokens_recent": float(np.median(ntok[w3.index])),
                    "sd_per1000": float(R["original"][((df["sample"] == "main") & (df.group == 0) & (df.wave == "W2")).to_numpy()].std(ddof=1))}
    # E: planned equivalence test of the 2026 replication gap (Amendment 1), and the same test on all 2026 pairs
    RR = json.load(open("revision_results.json"))
    c26 = RR["replication2026"]["combined_2026"]
    res["equivalence"] = {"planned_rep2026": RR["replication2026"]["tost_beta3"],
                          "all_2026": E.tost({"b": c26["b"], "se": c26["se"]}, 0.25)}
    json.dump(res, open("practical_results.json", "w"), indent=1, default=float)
    show(res)


def show(res):
    f = lambda e, d=2: f"{e['b']:.{d}f} [{e['lo']:.{d}f}, {e['hi']:.{d}f}]"
    for k, v in res["lists"].items():
        print(f"{k}: {v['n_words']} words, {v['n_found']} in benchmark, overlap with original {v['overlap_original']}; {v['examples'][:8]}")
    print("\nGAP (SD) by list and publication period")
    for k, g in res["gaps"].items():
        s = g["sd"]
        print(f"  {k:9s}", " | ".join(f"{n} {f(s[n])}" for n in ("2024-25", "2026")), "| trend/yr", f(s["trend"]),
              "| pre-check 24-25/26:", round(s["2024-25"]["b1"], 2), round(s["2026"]["b1"], 2))
        print("            ", " ".join(f"{n}: {f(s[n])}" for n, *_ in I.PERIODS))
        print("             share pp:", " | ".join(f"{n} {f(g['share'][n], 1)}" for n in ("2024-25", "2026")))
    print("\nROUTINE"); [print("  ", k, {n: f(e) + f" n={e['n_pairs']}" for n, e in v.items()} if "b" not in v else f(v)) for k, v in res["routine"].items()]
    print("\nSCREENING")
    for k, v in res["screening"].items():
        print(f"  {k}: cut {v['cutoff_per_1000']:.1f}/1000; comparison {v['flagged_comparison']:.1f}% {np.round(v['ci_comparison'], 1)}; "
              f"disclosing {v['flagged_disclosing']:.1f}% {np.round(v['ci_disclosing'], 1)}; diff CI {np.round(v['ci_difference'], 1)}")
    print("\nAUC", {k: (round(v["auc"], 2), round(v["lo"], 2), round(v["hi"], 2)) for k, v in res["auc"].items()})
    print("PLAIN", res["plain"], "\nEQUIV", res["equivalence"])


if __name__ == "__main__":
    main()
