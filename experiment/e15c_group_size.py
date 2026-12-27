"""E15c (Amendment 4, post hoc). How many papers does a user need before a word list points the right way?
Also: standard errors for the group means of the two new samples (Fig. fig_groups), and a check of whether study papers
were among the abstracts from which the original list was chosen. Runs in seconds. Writes practical_groupsize.json."""
import csv, gzip, json, math
import numpy as np
import e10_revision as E, e11_impact as I

df = I.load()
V = json.load(open("../marker_list/vintage_lists.json"))
sheet = sorted(csv.DictReader(open("../marker_list/rising2026_style_classification.csv")), key=lambda r: int(r["rank"]))
L = {"original": E.MARK, "renewed": [r["word"] for r in sheet if r["human_decision"] == "style"][:187], "V2025": V["V2025"]["words"]}
N, DRAWS, rng = (1, 2, 5, 10, 25, 50, 100, 200), 20000, np.random.default_rng(20261227)
out = {"draws": DRAWS, "sizes": list(N), "share_right": {}, "smallest_n_95": {}}
recent = df[df.wave == "W3"].copy()
for k in L:
    recent[k] = E.lex_rate(recent, L[k])


def mean_of_draws(x, n):
    """Average of n values drawn with replacement, DRAWS times, in blocks to keep memory small."""
    return np.concatenate([x[rng.integers(0, len(x), (DRAWS // 10, n))].mean(1) for _ in range(10)])


for k, c in (("original", "2024-25"), ("original", "2026"), ("renewed", "2026"), ("V2025", "2026")):
    r = recent[recent.cohort == c]
    d, o = (r.loc[r.group == g, k].to_numpy() for g in (1, 0))
    res = {}
    for n in N:
        a, b = mean_of_draws(d, n), mean_of_draws(o, n)
        res[str(n)] = float(((a > b) + 0.5 * np.isclose(a, b)).mean())
    key = f"{k}|{c}"
    exact = float(((d[:, None] > o[None]) + 0.5 * np.isclose(d[:, None], o[None])).mean())  # n = 1, all combinations
    assert abs(exact - res["1"]) < 0.015, (key, exact, res["1"])
    out["share_right"][key] = {**res, "n_papers": [len(d), len(o)], "means": [float(d.mean()), float(o.mean())]}
    out["smallest_n_95"][key] = next((n for n in N if res[str(n)] >= 0.95), None)

R = json.load(open("revision_results.json"))
out["group_means"] = {}
rate = E.lex_rate(df, E.MARK)
for s, stored in (("main", None), ("rep2425", "replication"), ("rep2026", "replication2026")):
    q = df[(df["sample"] == s)].assign(rate=rate[(df["sample"] == s).to_numpy()])
    for (c, g, w), x in q.groupby(["cohort", "group", "wave"]):
        a = x.groupby("author")["rate"].mean() if "author" in x else x.groupby("pair")["rate"].mean()
        m = {"mean": float(a.mean()), "se": float(a.std() / math.sqrt(len(a))), "n": int(len(a))}
        ref = R["mwi_means"][f"{c}|{g}|{w}"] if stored is None else {"mean": R[stored]["mwi_means"][f"{g}|{w}"]}
        assert abs(ref["mean"] - m["mean"]) < 1e-6, (s, c, g, w, ref, m)
        assert "se" not in ref or abs(ref["se"] - m["se"]) < 1e-6
        if stored:
            out["group_means"][f"{stored}|{g}|{w}"] = m
assert len(out["group_means"]) == 12
# The renewed and yearly lists were built without the study papers. The original list was fixed before the pairs existed.
der = {l.split()[0] for l in gzip.open("../marker_list/derivation_pmids.txt.gz", "rt") if l.strip()}
pmid = {}
for f in ("discloser_units.json", "control_units.json", "replication_units.json", "replication2026_units.json"):
    for u in json.load(open(f)):
        for x in ((u["disc"], u["ctrl"]) if "disc" in u else (u,)):
            if x.get("work_id"):  # papers that were not found in OpenAlex never became part of a pair
                pmid[x["work_id"]] = str(x.get("pmid") or "")
w3 = df[df.wave == "W3"]
hit = w3[w3.work_id.map(lambda i: pmid.get(i, "") in der)]
df["o"] = rate; df["o_z"] = I.zscore_on_main(df, "o")
early = df[df.cohort == "2024-25"]
fit = lambda q: {k: float(E.fit(q, "o_z")["d_w3"][k]) for k in ("b", "lo", "hi")}
out["overlap"] = {"derivation_abstracts": len(der), "analysed_papers_in_derivation": int(len(hit)), "pairs": int(hit.pair.nunique()),
                  "gap_2024_25": fit(early), "gap_2024_25_without_these_pairs": fit(early[~early.pair.isin(hit.pair)]),
                  "all_in_2024_25": bool((hit.cohort == "2024-25").all())}
print("overlap with the original list's source abstracts:", out["overlap"])
json.dump(out, open("practical_groupsize.json", "w"), indent=1)
for k, v in out["share_right"].items():
    print(k, {n: round(100 * v[str(n)]) for n in N}, "n for 95%:", out["smallest_n_95"][k], [round(m, 2) for m in v["means"]])
print("group means match the stored values")
