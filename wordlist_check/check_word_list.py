#!/usr/bin/env python3
"""Check whether a list of "AI words" still separates papers whose authors disclosed AI writing help from matched
papers without such a disclosure.

    python3 check_word_list.py my_words.txt            # one word per line, or separated by commas or spaces
    python3 check_word_list.py my_words.txt --csv result.csv

For every publication period it prints the GAP: how much more the listed words rose in the abstracts of disclosing
authors than in those of matched authors, both measured against the same authors' own abstracts from 2019-21. The unit
is the standard deviation (SD) of single abstracts before ChatGPT. A gap of 0 means the list cannot tell the groups
apart. The method and the benchmark are described in the paper (see README.md). Needs Python 3.8+ and numpy only.

The result is about the LIST. It says nothing about whether any single paper was written with AI."""
import argparse, csv, gzip, math, os, re, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PERIODS = [("2024", "2024-01-01", "2024-12-31"), ("2025, January-June", "2025-01-01", "2025-06-30"),
           ("2025, July-December", "2025-07-01", "2025-12-31"), ("2026, January-March", "2026-01-01", "2026-03-31"),
           ("2026, April-June", "2026-04-01", "2026-06-30"), ("2026, from July", "2026-07-01", "2026-12-31")]
WEAK = 0.5  # a range that includes 0 and stays below this many SD is read as "no signal"


def read_words(path):
    if not os.path.isfile(path):
        sys.exit(f"Cannot find the file {path}. Give the path to a text file with your words.")
    text = re.sub(r"#.*", " ", open(path, encoding="utf-8").read().lower())
    words = list(dict.fromkeys(re.findall(r"[a-z]+(?:-[a-z]+)*", text)))
    if not words:
        sys.exit(f"No words found in {path}. Put one word per line, or separate words with commas or spaces.")
    return words


def load_benchmark(folder=os.path.join(HERE, "benchmark")):
    with np.load(os.path.join(folder, "word_counts.npz")) as f:
        z = {k: f[k] for k in f.files}  # read once: one block of abstract numbers and counts per word
    vocab = {w: i for i, w in enumerate(gzip.open(os.path.join(folder, "words.txt.gz"), "rt").read().split())}
    with gzip.open(os.path.join(folder, "abstracts.csv.gz"), "rt", newline="") as f:
        rows = list(csv.DictReader(f))
    col = lambda k, t=float: np.array([t(r[k]) for r in rows])
    B = {"pair": col("pair", int), "disclosing": col("disclosing", int), "years": col("years", str),
         "year_code": np.array([("2014-16", "2019-21", "2024-26").index(r["years"]) for r in rows]),
         "main_sample": col("sample", str) == "main", "group": col("issue_year_group", str),
         "published": col("published", str),
         "n_words": col("n_words"), "log_authors": np.log(col("n_authors")), "structured": col("structured")}
    return z, vocab, B


def word_rate(words, z, vocab, B):
    """Listed words per 1,000 words of each abstract, and the listed words the benchmark knows."""
    hits = np.zeros(len(B["pair"]))
    found = [w for w in words if w in vocab]
    for w in found:
        a, b = z["indptr"][vocab[w]], z["indptr"][vocab[w] + 1]
        np.add.at(hits, z["indices"][a:b], z["data"][a:b].astype(float))
    return 1000 * hits / B["n_words"], found


def gap(y, B, keep):
    """Weighted regression with a constant for every author (each author-period counts once); standard errors
    allow for several abstracts from the same author. Returns the gap, its 95% interval and the pre-ChatGPT check."""
    y = y[keep]
    d, when = B["disclosing"][keep], B["year_code"][keep]
    author = np.unique(B["pair"][keep] * 2 + d, return_inverse=True)[1]
    early, recent = (when == 0).astype(float), (when == 2).astype(float)
    cell = author * 3 + when
    w = 1 / np.bincount(cell)[cell]
    X = np.column_stack([d * early, d * recent, early, recent, B["log_authors"][keep], B["structured"][keep],
                         np.log(B["n_words"][keep])])
    tot = np.bincount(author, weights=w)
    demean = lambda M: M - (np.column_stack([np.bincount(author, weights=w * M[:, j]) for j in range(M.shape[1])])
                            / tot[:, None])[author]
    s = np.sqrt(w)[:, None]
    Xs, ys = demean(X) * s, (demean(y[:, None]) * s).ravel()
    bread = np.linalg.inv(Xs.T @ Xs)
    b = bread @ Xs.T @ ys
    score = np.zeros((author.max() + 1, X.shape[1]))
    np.add.at(score, author, Xs * (ys - Xs @ b)[:, None])
    n, g, k = len(y), author.max() + 1, X.shape[1] + author.max() + 1
    V = bread @ (score.T @ score) @ bread * (g / (g - 1)) * ((n - 1) / (n - k))
    out = {}
    for name, i in (("before", 0), ("gap", 1)):
        se = math.sqrt(V[i, i])
        out[name] = (float(b[i]), float(b[i] - 1.959964 * se), float(b[i] + 1.959964 * se))
    out["pairs"] = len(np.unique(B["pair"][keep]))
    return out


def reading(lo, hi):
    if lo > 0:
        return "separates"
    if hi < 0:
        return "points the wrong way"
    return "no signal" if hi < WEAK else "unclear (too few pairs)"


def check(words, bench=None):
    z, vocab, B = bench or load_benchmark()
    rate, found = word_rate(words, z, vocab, B)
    if not found:
        sys.exit("None of these words occurs in the benchmark abstracts.")
    ref = B["main_sample"] & (B["disclosing"] == 0) & (B["years"] == "2019-21")
    y = (rate - rate[ref].mean()) / rate[ref].std(ddof=1)
    rows = []
    # a few papers carry a date just outside the range; they belong to the first or last period
    day = np.array([min(max(x, PERIODS[0][1]), PERIODS[-1][2]) for x in B["published"]])
    for name, a, b in PERIODS:
        rows.append((name, gap(y, B, (day >= a) & (day <= b))))
    for name, g in (("All 2024-25 papers", "2024-25"), ("All 2026 papers", "2026")):
        rows.append((name, gap(y, B, B["group"] == g)))
    return rows, found


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("word_list", help="text file with the words to check")
    p.add_argument("--csv", help="also write the table to this file")
    a = p.parse_args()
    words = read_words(a.word_list)
    rows, found = check(words)
    missing = [w for w in words if w not in found]
    print(f"\nWord list: {a.word_list}  ({len(words)} words, {len(found)} found in the benchmark)")
    if missing:
        print("Not found:", ", ".join(missing[:20]) + (" ..." if len(missing) > 20 else ""))
    print(f"\n{'Papers published':24s}{'Pairs':>6s}   {'Gap in SD (95% interval)':28s} Reading")
    for name, r in rows:
        if name.startswith("All 2024"):
            print()
        g, lo, hi = r["gap"]
        print(f"{name:24s}{r['pairs']:6d}   {g:5.2f} ({lo:5.2f} to {hi:5.2f}){'':8s}{reading(lo, hi)}")
    print("\nCheck on the years before ChatGPT (should be close to 0): "
          + "; ".join(f"{n[4:-7]} {r['before'][0]:.2f} ({r['before'][1]:.2f} to {r['before'][2]:.2f})" for n, r in rows[-2:]))
    print('\n"separates": the whole interval is above 0.  "no signal": it includes 0 and stays below 0.5 SD.'
          '\n"points the wrong way": the whole interval is below 0.'
          '\nThis tests the list, not any single paper. Even a list that separates the groups misses most disclosing'
          '\npapers and flags some others, so do not use it to judge one manuscript.\n')
    if a.csv:
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["papers_published", "pairs", "gap_sd", "low", "high", "reading", "before_chatgpt_sd"])
            for name, r in rows:
                w.writerow([name, r["pairs"], *(f"{v:.4f}" for v in r["gap"]), reading(*r["gap"][1:]), f"{r['before'][0]:.4f}"])
        print("Table written to", a.csv)


if __name__ == "__main__":
    main()
