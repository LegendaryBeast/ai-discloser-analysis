"""Build the data behind wordlist_check/: word counts of all 44,079 benchmark abstracts (no text, no author names) and
the word lists used in the paper. Words that occur in fewer than 3 abstracts are left out unless they are on one of the
lists; the total word count of each abstract still includes them. Then checks that check_word_list.py reproduces
practical_results.json and that build_word_list.py returns the 2025 and early-2026 lists from the original abstracts."""
import csv, gzip, json, os, sys, tempfile
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
import e11_impact as I
from textmetrics import TOKEN

OUT = "../wordlist_check"
YEARS = {"W1": "2014-16", "W2": "2019-21", "W3": "2024-26"}


def build(L):
    df = I.load().reset_index(drop=True)
    cv = CountVectorizer(token_pattern=TOKEN.pattern, lowercase=True)
    X = cv.fit_transform(df["text"]).tocsc()
    words = cv.get_feature_names_out()
    listed = {w for ws in L.values() for w in ws}
    keep = (np.diff(X.indptr) >= 3) | np.isin(words, sorted(listed))
    X, words = X[:, keep], words[keep]
    X.sort_indices()
    np.savez_compressed(f"{OUT}/benchmark/word_counts.npz", data=np.minimum(X.data, 65535).astype(np.uint16),
                        indices=X.indices.astype(np.uint16 if len(df) < 65536 else np.uint32), indptr=X.indptr.astype(np.int64))
    with gzip.open(f"{OUT}/benchmark/words.txt.gz", "wt") as f:
        f.write("\n".join(words))
    with gzip.open(f"{OUT}/benchmark/abstracts.csv.gz", "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "disclosing", "years", "sample", "issue_year_group", "published", "n_words", "n_authors", "structured"])
        for r in df.itertuples():
            w.writerow([r.pair, r.group, YEARS[r.wave], r.sample, r.cohort, r.date.isoformat(), r.n_tokens, r.n_authors, int(r.structured)])
    print(f"{X.shape[0]} abstracts, {len(words)} words, {X.nnz} counts")


def lists():
    V = json.load(open("../marker_list/vintage_lists.json"))
    P = json.load(open("../marker_list/published_lists.json"))
    sheet = sorted(csv.DictReader(open("../marker_list/rising2026_style_classification.csv")), key=lambda r: int(r["rank"]))
    L = {"original_2024-25": ("Original list of the paper: words unusually common in both 2024 and 2025, checked by hand",
                              json.load(open("../marker_list/marker_list_v1.json"))["words"]),
         "renewed_2025-26": ("Renewed list: words that rose from 2025 to 2026, checked by hand",
                             [r["word"] for r in sheet if r["human_decision"] == "style"][:187]),
         "yearly_2024": ("Yearly list: words of 2024 against the 2021-22 trend, automatic rule", V["V2024"]["words"]),
         "yearly_2025": ("Yearly list: words that rose from 2024 to 2025, automatic rule", V["V2025"]["words"]),
         "yearly_2026_jan-may": ("Yearly list: words that rose from 2025 to January-May 2026, automatic rule", V["V2026a"]["words"])}
    for k, v in P.items():
        L["published_" + k] = (f"{v['label']}. {v['where']}", v["words"])
    for k, (note, ws) in L.items():
        with open(f"{OUT}/lists/{k}.txt", "w") as f:
            f.write(f"# {note}\n" + "\n".join(ws) + "\n")
    return {k: ws for k, (_, ws) in L.items()}


def verify(L):
    sys.path.insert(0, OUT)
    import check_word_list as C
    R = json.load(open("practical_results.json"))["gaps"]
    name = {"original_2024-25": "original", "renewed_2025-26": "renewed", "yearly_2024": "V2024", "yearly_2025": "V2025",
            "yearly_2026_jan-may": "V2026a", **{k: k[len("published_"):] for k in L if k.startswith("published_")}}
    per = [n for n, *_ in I.PERIODS] + ["2024-25", "2026"]
    bench, worst = C.load_benchmark(), 0
    for k, ws in L.items():
        rows, _ = C.check(ws, bench)
        for (n, r), p in zip(rows, per):
            e = R[name[k]]["sd"][p]
            worst = max(worst, abs(r["gap"][0] - e["b"]), abs(r["gap"][1] - e["lo"]), abs(r["gap"][2] - e["hi"]), abs(r["before"][0] - e["b1"]))
            assert r["pairs"] == e["n_pairs"], (k, p)
    print(f"tool against the paper: largest difference {worst:.2e} over {len(L)} lists x {len(per)} periods")
    return worst


def verify_builder(L):
    """The building program must return the paper's lists. Needs the abstracts, which the public release does not contain."""
    if not all(os.path.exists(f"../marker_list/{f}.jsonl.gz") for f in ("corpus", "population_2026")):
        print("building program not checked: run rehydrate.py first to restore the abstracts")
        return
    sys.path.insert(0, OUT)
    import build_word_list as W
    from e15_practical import AI_TOPIC, MIN_DOCS, MIN_GAP, MIN_RATIO, is_excluded, load_exclusions, sampled_days, study_pmids
    assert W.ABOUT_AI == AI_TOPIC and W.WORD.pattern == TOKEN.pattern
    assert (W.MIN_ABSTRACTS, W.MIN_GROWTH, W.MIN_RATIO) == (MIN_DOCS, MIN_GAP, MIN_RATIO)
    (orcids, names), skip, day = load_exclusions(), study_pmids(), sampled_days()
    with tempfile.TemporaryDirectory() as tmp:
        F = {y: open(f"{tmp}/{y}.txt", "w", encoding="utf-8") for y in ("2024", "2025", "2026")}
        put = lambda y, r: F[y].write(" ".join(r["abstract"].split()) + "\n")
        with gzip.open("../marker_list/corpus.jsonl.gz", "rt") as f:
            for r in map(json.loads, f):
                if str(r["year"]) in F and int(r["pmid"]) % 2 == 0 and str(r["pmid"]) not in skip and not is_excluded(r, orcids, names):
                    put(str(r["year"]), r)
        with gzip.open("../marker_list/population_2026.jsonl.gz", "rt") as f:
            for k, r in enumerate(map(json.loads, f)):
                if day[k] < 5 and int(r["pmid"]) % 2 == 0 and str(r["pmid"]) not in skip:
                    put("2026", r)
        for f in F.values():
            f.close()
        for old, new, name, before in (("2024", "2025", "yearly_2025", ["yearly_2024"]),
                                       ("2025", "2026", "yearly_2026_jan-may", ["yearly_2024", "yearly_2025"])):
            out = [w for b in before for w in L[b]]
            words, met, n0, n1 = W.build(f"{tmp}/{old}.txt", f"{tmp}/{new}.txt", out, 187)
            assert [w for w, _, _ in words] == L[name], f"the building program does not return {name}"
            again = {w for w, _, _ in W.build(f"{tmp}/{old}.txt", f"{tmp}/{new}.txt", (), 187)[0]}
            print(f"building program returns {name} exactly ({n0} and {n1} abstracts, {met} words meet the rule); "
                  f"{len(again & set(out))} of 187 words would come from earlier lists if these were not left out")


if __name__ == "__main__":
    L = lists()
    build(L)
    w = verify(L)
    assert w < 1e-6, "the tool does not reproduce the paper"
    verify_builder(L)
