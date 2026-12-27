"""E15b (post hoc, after seeing E15).
1. Why does the ten-word list of Kobak et al. still separate the groups in 2026? Splits it into the words it shares with
   the original 2024-25 list and the two it does not ('across', 'within').
2. Does one common word carry a list? Leaves out each of the 40 most used words in turn, and the 20 most used together.
3. How sharply did an ordinary word such as 'across' rise? Share of random PubMed abstracts that contain it, by year.
Also counts the constants quoted in the text. Writes practical_followup.json."""
import collections, csv, gzip, json, re
import numpy as np
import e10_revision as E, e11_impact as I
from textmetrics import FW_INDEX

df = I.load()
P = json.load(open("../marker_list/published_lists.json"))["kobak10"]["words"]
orig = set(E.MARK)
out = {"kobak_split": {}}
for lab, ws in (("shared with the original list", [w for w in P if w in orig]), ("across, within", [w for w in P if w not in orig]),
                ("without across", [w for w in P if w != "across"])):
    df["x"] = E.lex_rate(df, ws); df["x_z"] = I.zscore_on_main(df, "x")
    out["kobak_split"][lab] = {"words": ws, **{c: {k: E.fit(df[df.cohort == c], "x_z")["d_w3"][k] for k in ("b", "lo", "hi")}
                                              for c in ("2024-25", "2026")}}
# 2. leave-out check
from sklearn.feature_extraction.text import CountVectorizer
from textmetrics import TOKEN
V = json.load(open("../marker_list/vintage_lists.json"))
sheet = sorted(csv.DictReader(open("../marker_list/rising2026_style_classification.csv")), key=lambda r: int(r["rank"]))
L = {"original": (E.MARK, "2024-25"), "V2024": (V["V2024"]["words"], "2024-25"),
     "renewed": ([r["word"] for r in sheet if r["human_decision"] == "style"][:187], "2026"),
     "V2025": (V["V2025"]["words"], "2026"), "V2026a": (V["V2026a"]["words"], "2026")}
voc = sorted({w for ws, _ in L.values() for w in ws if w.isalpha()})
X = CountVectorizer(token_pattern=TOKEN.pattern, lowercase=True, vocabulary=voc).fit_transform(df["text"]).tocsc()
cnt = {w: np.asarray(X[:, i].todense()).ravel() for i, w in enumerate(voc)}
nt, out["leave_out"] = df["n_tokens"].to_numpy(), {}
def gap(counts, c):
    df["x"] = 1000 * counts / nt; df["x_z"] = I.zscore_on_main(df, "x")
    return {k: float(E.fit(df[df.cohort == c], "x_z")["d_w3"][k]) for k in ("b", "lo", "hi")}
for k, (ws, c) in L.items():
    total = np.round(E.lex_rate(df, ws) * nt / 1000)  # includes hyphenated forms
    recent = ((df.cohort == c) & (df.wave == "W3")).to_numpy()
    top = sorted((w for w in ws if w in cnt), key=lambda w: -cnt[w][recent].sum())
    one = {w: gap(total - cnt[w], c) for w in top[:40]}
    lo, hi = min(one, key=lambda w: one[w]["b"]), max(one, key=lambda w: one[w]["b"])
    out["leave_out"][k] = {"cohort": c, "full": gap(total, c), "min_word": lo, "min": one[lo], "max_word": hi, "max": one[hi],
                           "top_word_share": float(cnt[top[0]][recent].sum() / total[recent].sum()), "top_word": top[0],
                           "without_top20": gap(total - sum(cnt[w] for w in top[:20]), c)}
# 3. share of random abstracts with an ordinary or a famous word, by year; and the constants quoted in the text
WATCH = {"across": r"\bacross\b", "whereas": r"\bwhereas\b", "delve": r"\bdelv(?:e|es|ed|ing)\b"}
WATCH = {w: re.compile(r) for w, r in WATCH.items()}
have, tot = collections.defaultdict(collections.Counter), collections.Counter()
n = collections.Counter(); days = collections.defaultdict(set)
for f in ("../marker_list/corpus.jsonl.gz", "../marker_list/population_2026.jsonl.gz"):
    with gzip.open(f, "rt") as fh:
        for line in fh:
            r = json.loads(line); y = "2026" if "2026" in f else str(r["year"]); a = r["abstract"].lower(); tot[y] += 1
            for w, rx in WATCH.items():
                have[w][y] += rx.search(a) is not None
            if y != "2026":
                n[y] += 1; days[y].add(r["edat"])
out["word_share"] = {w: {y: 100 * have[w][y] / tot[y] for y in sorted(tot)} for w in WATCH}
out["constants"] = {"population_total": sum(n.values()), "population_by_year": dict(n), "days_per_year": {k: len(v) for k, v in days.items()},
    "candidates": sum(1 for _ in open("../marker_list/candidates.csv")) - 1, "style": len(E.MARK), "content": len(E.CONTENT),
    "strict": len(E.STRICT), "polysemous": len(E.POLYSEMOUS), "function_words": len(FW_INDEX),
    "abstracts_all_samples": int(len(df)), "authors_all_samples": int(df.author.nunique()), "pairs_all_samples": int(df.pair.nunique())}
json.dump(out, open("practical_followup.json", "w"), indent=1, default=float)
for k, v in out["kobak_split"].items(): print(k, len(v["words"]), {c: tuple(round(v[c][x], 2) for x in ("b", "lo", "hi")) for c in ("2024-25", "2026")})
print(out["constants"])
for k, v in out["leave_out"].items(): print(k, v["cohort"], {x: (tuple(round(v[x][y], 2) for y in ("b", "lo", "hi"))) for x in ("full", "min", "max", "without_top20")}, v["min_word"], v["max_word"], v["top_word"], round(v["top_word_share"], 3))
print({w: {y: round(p, 1) for y, p in v.items()} for w, v in out["word_share"].items()})
