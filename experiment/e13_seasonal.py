"""E13 (exploratory, round-4 revision): seasonal benchmark for the 2026 forward test of prevalence.

The forward test (e12 study2_forward) compares the first five sampled days of 2026 (13 Jan - 11 May) with the last
five (29 May - 21 Sep): the frozen lexicon's share fell and the forward list's share rose. Both could be seasonal
(topic or format mix varying over the year) rather than trends. Each earlier year of the population sample also has
ten sampled days, one per tenth of the year, so the same within-year contrast (last five days minus first five, on the
held-out odd-PMID halves) can be computed for every year 2019-2025. Pre-LLM years (2019-22) show how large a
within-year change is without LLM-driven trends.

Light computation on data already on disk (no network). Writes seasonal_results.json."""
import collections, gzip, json, math, sys

import numpy as np

from textmetrics import TOKEN

sys.path.insert(0, "../marker_list")
from m6_lexicon2026 import AI_TOPIC, index_pmids  # noqa: E402
from m2_excess import MIN_RATIO, MIN_GAP, MIN_DOCS  # noqa: E402


def sampled_days(path="../marker_list/population_2026.jsonl.gz"):
    """Day index (0-9) of each 2026 record (same rule as e12_extensions.sampled_days: records are written day by
    day in chronological order, and a new day starts where the running median PMID jumps)."""
    p = [int(json.loads(line)["pmid"]) for line in gzip.open(path, "rt")]
    w, starts = 250, [0]
    med = [np.median(p[i:i + w]) for i in range(0, len(p), w)]
    for k in range(1, len(med)):
        if abs(med[k] - med[k - 1]) > 20000:
            b = k * w
            mid = (med[k] + med[k - 1]) / 2
            starts.append(next(i for i in range(b - w, b + w) if all(x > mid for x in p[i:i + 50])))
    assert len(starts) == 10, starts
    return np.searchsorted(starts, np.arange(len(p)), side="right") - 1


def main():
    v1 = json.load(open("../marker_list/marker_list_v1.json"))
    v1all = set(v1["words"]) | set(v1["excluded_content_words"])
    skip = index_pmids()
    # (year, half-of-year, pmid parity) -> list of token sets; half 0 = first five sampled days, 1 = last five
    recs = collections.defaultdict(list)
    days = collections.defaultdict(set)
    rows = []
    with gzip.open("../marker_list/corpus.jsonl.gz", "rt") as f:
        for line in f:
            r = json.loads(line)
            days[int(r["year"])].add(r["edat"])
            rows.append((int(r["year"]), r["edat"], int(r["pmid"]) % 2, r["abstract"]))
    order = {y: sorted(d) for y, d in days.items()}
    for y, d in order.items():
        assert len(d) == 10, (y, len(d))
    for y, e, par, txt in rows:
        recs[(y, int(order[y].index(e) >= 5), par)].append(set(TOKEN.findall(txt.lower())))
    del rows
    day = sampled_days()
    with gzip.open("../marker_list/population_2026.jsonl.gz", "rt") as f:
        for k, line in enumerate(f):
            r = json.loads(line)
            if r["pmid"] in skip:
                continue
            recs[(2026, int(day[k] >= 5), int(r["pmid"]) % 2)].append(set(TOKEN.findall(r["abstract"].lower())))

    # the two word lists of the forward test, rebuilt exactly as in e12_extensions.study2_forward
    count = lambda ds: collections.Counter(w for s in ds for w in s)
    d25 = recs[(2025, 0, 0)] + recs[(2025, 1, 0)]
    d26a = recs[(2026, 0, 0)]
    c25, c26 = count(d25), count(d26a)
    n25, n26 = len(d25), len(d26a)
    rising = [w for w, c in c26.items() if c >= MIN_DOCS and w.isalpha() and w not in AI_TOPIC and w not in v1all
              and c / n26 - c25.get(w, 0) / n25 >= MIN_GAP and (w not in c25 or (c / n26) / (c25[w] / n25) >= MIN_RATIO)]
    odd22 = recs[(2022, 0, 1)] + recs[(2022, 1, 1)]
    df22 = count(odd22)
    n22 = len(odd22)
    rare = lambda ws: sorted(w for w in ws if df22.get(w, 0) / n22 < 0.01)
    frozen = rare(v1["words"])
    gain = lambda w: c26.get(w, 0) / n26 - c25.get(w, 0) / n25
    forward = sorted(sorted(rare(rising), key=gain, reverse=True)[:len(frozen)])

    out = {"n_words": len(frozen), "n_rising": len(rising), "years": {}}
    for name, ws in (("frozen", frozen), ("forward", forward)):
        W = set(ws)
        for y in sorted({k[0] for k in recs}):
            a, b = recs[(y, 0, 1)], recs[(y, 1, 1)]
            sa, sb = float(np.mean([bool(s & W) for s in a])), float(np.mean([bool(s & W) for s in b]))
            se = math.sqrt(sa * (1 - sa) / len(a) + sb * (1 - sb) / len(b))
            out["years"].setdefault(str(y), {"n_first": len(a), "n_last": len(b)})[name] = {
                "first": sa, "last": sb, "b": sb - sa, "lo": sb - sa - 1.96 * se, "hi": sb - sa + 1.96 * se}
    pre = [str(y) for y in (2019, 2020, 2021, 2022)]
    for name in ("frozen", "forward"):
        diffs = [out["years"][y][name]["b"] for y in pre]
        out[f"pre_llm_{name}"] = {"min": min(diffs), "max": max(diffs), "max_abs": max(map(abs, diffs))}
    json.dump(out, open("seasonal_results.json", "w"), indent=1)
    for y, v in out["years"].items():
        print(y, v["n_first"], v["n_last"], {k: round(100 * v[k]["b"], 1) for k in ("frozen", "forward")})
    print({k: v for k, v in out.items() if k.startswith("pre_llm")})


if __name__ == "__main__":
    main()
