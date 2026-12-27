"""E15d (Amendment 5): does the yearly routine depend on the random abstracts that a user happens to draw?
G1 repeats the routine with the unused half of the random abstracts, G2 varies the number of abstracts, G3 the part of the
year. Lists are scored with the checking program, whose results equal those of e10/e15. Writes practical_sampling.json."""
import collections, datetime as dt, gzip, json, math, sys

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

import e10_revision as E
import e11_impact as I
from e15_practical import AI_TOPIC, MIN_DOCS, MIN_GAP, MIN_RATIO, N, SPLIT, is_excluded, load_exclusions, sampled_days, study_pmids
from textmetrics import TOKEN

sys.path.insert(0, "../wordlist_check")
import check_word_list as C  # noqa: E402

SIZES, DRAWS, rng = (2000, 5000, 10000, 15000), 50, np.random.default_rng(20261227)


def abstracts():
    """Binary word matrix of the random abstracts with year, sampled day (1-10) and half (even or odd PubMed number)."""
    (orcids, names), skip = load_exclusions(), study_pmids()
    text, info = [], []
    with gzip.open("../marker_list/corpus.jsonl.gz", "rt") as f:
        for r in map(json.loads, f):
            y, odd = int(r["year"]), int(r["pmid"]) % 2
            if (y in (2024, 2025) or (odd and y in (2021, 2022))) and str(r["pmid"]) not in skip and not is_excluded(r, orcids, names):
                text.append(r["abstract"]); info.append((y, r["edat"], odd))
    day = sampled_days()
    with gzip.open("../marker_list/population_2026.jsonl.gz", "rt") as f:
        for k, r in enumerate(map(json.loads, f)):
            if day[k] < 5 and str(r["pmid"]) not in skip:
                text.append(r["abstract"]); info.append((2026, f"day{day[k]}", int(r["pmid"]) % 2))
    cv = CountVectorizer(token_pattern=TOKEN.pattern, lowercase=True, binary=True, dtype=np.int32)
    X = cv.fit_transform(text)
    year = np.array([i[0] for i in info]); odd = np.array([i[2] for i in info])
    order = {y: {d: k + 1 for k, d in enumerate(sorted({i[1] for i in info if i[0] == y}))} for y in set(year)}
    return X, np.array(cv.get_feature_names_out()), year, np.array([order[i[0]][i[1]] for i in info]), odd


def choose(words, usable, now, n1, expected, leave_out=()):
    """The rule of the routine: `now` holds counts in the newest year, `expected` the share without a rise."""
    p = now / n1
    ok = usable & (now >= MIN_DOCS) & (p - expected >= MIN_GAP) & ((expected == 0) | (p / np.where(expected > 0, expected, 1) >= MIN_RATIO))
    rows = sorted(((p[i] - expected[i], words[i]) for i in np.flatnonzero(ok) if words[i] not in leave_out), reverse=True)
    return [w for _, w in rows[:N]]


def main():
    X, words, year, day, odd = abstracts()
    usable = np.array([w.isalpha() and w not in AI_TOPIC for w in words])
    count = lambda m: (np.asarray(X[m].sum(0)).ravel().astype(float), int(m.sum()))
    share = lambda m: (lambda c, n: c / n)(*count(m))
    V = json.load(open("../marker_list/vintage_lists.json"))
    paper = {v: V[v]["words"] for v in ("V2024", "V2025", "V2026a")}
    z, vocab, B = C.load_benchmark()
    ref = B["main_sample"] & (B["disclosing"] == 0) & (B["years"] == "2019-21")

    def score(ws):
        r, _ = C.word_rate(ws, z, vocab, B)
        return (r - r[ref].mean()) / r[ref].std(ddof=1)

    in26, in25 = B["group"] == "2026", B["group"] == "2024-25"
    est = lambda y, keep: dict(zip(("b", "lo", "hi"), C.gap(y, B, keep)["gap"]))

    # the rule and the scoring must give back the numbers of the paper
    even = odd == 0
    now, n1 = count(even & (year == 2025))
    assert choose(words, usable, now, n1, share(even & (year == 2024)), set(paper["V2024"])) == paper["V2025"]
    R = json.load(open("practical_results.json"))
    assert abs(est(score(paper["V2025"]), in26)["b"] - R["gaps"]["V2025"]["sd"]["2026"]["b"]) < 1e-9

    res = {"n_abstracts": {}, "lists": {}, "gaps": {}}
    # G1: the routine with the other half
    o = odd == 1
    s21, s22 = share(o & (year == 2021)), share(o & (year == 2022))
    new, used = {}, set()
    for v, y, expected in (("V2024", 2024, s22 + np.maximum(s22 - s21, 0) * 2), ("V2025", 2025, share(o & (year == 2024))),
                           ("V2026a", 2026, share(o & (year == 2025)))):
        now, n1 = count(o & (year == y))
        new[v] = choose(words, usable, now, n1, expected, used)
        used |= set(new[v])
        res["n_abstracts"][v] = n1
        res["lists"][v] = {"n_words": len(new[v]), "shared_with_paper": len(set(new[v]) & set(paper[v])), "words": new[v]}
        s = score(new[v])
        res["gaps"][v] = {"2024-25": est(s, in25), "2026": est(s, in26)}

    df = I.load().reset_index(drop=True)
    assert len(df) == len(B["pair"]) and (df["n_tokens"].to_numpy() == B["n_words"]).all()  # same rows in the same order
    seg = df["date"].map(lambda d: None if d < dt.date(2026, 1, 1) else "V2025" if d <= SPLIT else "V2026a")

    def schedule(L):
        """Renewed on schedule against never renewed in papers of 2026, as in e15_practical (Amendment 3 B)."""
        s = df[seg.notna()].copy()
        s["seg"] = seg[seg.notna()]
        S = {v: score(L[v])[s.index] for v in L}
        s["renewed"] = np.where(s.seg == "V2025", S["V2025"], S["V2026a"])
        s["never"] = S["V2024"]
        s["difference"] = s["renewed"] - s["never"]
        w1, w3 = (s.wave == "W1").astype(float), (s.wave == "W3").astype(float)
        x = s.assign(log_na=np.log(s.n_authors), log_nt=np.log(s.n_tokens))
        cols = ["d_w3", "d_w1", "log_na", "structured", "log_nt"]
        for v in s.seg.unique():
            x[f"W1_{v}"], x[f"W3_{v}"] = w1 * (s.seg == v), w3 * (s.seg == v)
            cols += [f"W1_{v}", f"W3_{v}"]
        out = {}
        for y in ("renewed", "never", "difference"):
            b, cov = E.fe_fit(x, y, cols)
            se = math.sqrt(cov[0, 0])
            out[y] = {"b": float(b[0]), "lo": float(b[0] - 1.96 * se), "hi": float(b[0] + 1.96 * se)}
        return out

    old = schedule(paper)
    for k, want in (("renewed", R["routine"]["renewed on schedule"]["2026"]), ("never", R["routine"]["never renewed"]["2026"]),
                    ("difference", R["routine"]["difference_2026"])):
        assert abs(old[k]["b"] - want["b"]) < 1e-9 and abs(old[k]["lo"] - want["lo"]) < 1e-9, (k, old[k], want)
    res["schedule"] = schedule(new)

    # G2: number of abstracts per year
    rows24, rows25 = np.flatnonzero(even & (year == 2024)), np.flatnonzero(even & (year == 2025))
    out24 = set(paper["V2024"])
    take = lambda rows, n: np.asarray(X[np.sort(rng.choice(rows, n, replace=False))].sum(0)).ravel().astype(float)
    res["size"] = {}
    for n in SIZES:
        g, k, same = [], [], []
        for _ in range(DRAWS):
            ws = choose(words, usable, take(rows25, n), n, take(rows24, n) / n, out24)
            k.append(len(ws)); same.append(len(set(ws) & set(paper["V2025"]))); g.append(est(score(ws), in26))
        b = np.array([e["b"] for e in g])
        res["size"][n] = {"words_median": float(np.median(k)), "shared_median": float(np.median(same)), "gap_median": float(np.median(b)), "p5": float(np.percentile(b, 5)),
                          "p95": float(np.percentile(b, 95)), "share_separates": float(np.mean([e["lo"] > 0 for e in g]))}

    # G3: part of the year
    res["part"] = {}
    for lab, a, b in (("January to mid-April", 1, 3), ("mid-April to mid-September", 4, 7), ("mid-September to December", 8, 10)):
        m = even & (day >= a) & (day <= b)
        now, n1 = count(m & (year == 2025)); _, n0 = count(m & (year == 2024))
        ws = choose(words, usable, now, n1, share(m & (year == 2024)), out24)
        res["part"][lab] = {"n_older": n0, "n_newer": n1, "n_words": len(ws), "shared_with_paper": len(set(ws) & set(paper["V2025"])),
                            **est(score(ws), in26), "examples": ws[:8]}
    json.dump(res, open("practical_sampling.json", "w"), indent=1)
    f = lambda e: f"{e['b']:.2f} ({e['lo']:.2f} to {e['hi']:.2f})"
    for v in new:
        print("G1", v, res["n_abstracts"][v], "abstracts; shared words", res["lists"][v]["shared_with_paper"], "of", res["lists"][v]["n_words"],
              "| 2024-25", f(res["gaps"][v]["2024-25"]), "| 2026", f(res["gaps"][v]["2026"]))
    print("G1 schedule 2026:", {k: f(v) for k, v in res["schedule"].items()})
    for n, v in res["size"].items():
        print("G2", n, {k: round(x, 2) for k, x in v.items()})
    for n, v in res["part"].items():
        print("G3", n, {k: x for k, x in v.items() if k not in ("b", "lo", "hi")}, f(v))


if __name__ == "__main__":
    main()
