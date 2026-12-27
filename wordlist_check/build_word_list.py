#!/usr/bin/env python3
"""Build a list of "AI words" from two files of abstracts: one of the year before and one of the newest year.

    python3 build_word_list.py abstracts_2025.txt abstracts_2026.txt --out my_words.txt
    python3 build_word_list.py abstracts_2025.txt abstracts_2026.txt --leave-out old_list.txt --out my_words.txt

Each file holds random abstracts of one year: at least 10,000, from all months. Two formats work: files saved from the PubMed website in the format
"PubMed", and plain text with one abstract per line. Files that end in .gz can be read as well.

A word is kept if
  - at least 30 abstracts of the newest year contain it,
  - its share of abstracts has grown at least 1.5-fold, and
  - its share has grown by at least 0.05 percentage points.
Words that refer to AI itself are left out, and so are the words of the lists given with --leave-out. The words whose
share has grown most form the list. This is the rule of the yearly lists in the paper. Needs Python 3.8+ and nothing else.

Check the new list with check_word_list.py before you use it."""
import argparse, collections, gzip, os, re, sys

WORD = re.compile(r"[a-z]+(?:-[a-z]+)*")
MIN_ABSTRACTS, MIN_RATIO, MIN_GROWTH = 30, 1.5, 0.0005
ENOUGH = 10000  # abstracts per year; with fewer, the lists became clearly weaker in our tests
ABOUT_AI = {"ai", "artificial", "intelligence", "llm", "llms", "chatgpt", "gpt", "generative", "chatbot", "chatbots",
            "agentic", "agent", "agents", "prompt", "prompts", "prompting", "transformer", "transformers", "multimodal",
            "language", "machine", "learning", "deep", "neural", "algorithm", "algorithms", "model", "models"}
LABEL = re.compile(r"(?:^|(?<=[.?!:;)\]] ))[A-Z][A-Z0-9 ,/&'()-]{2,80}: ")  # section labels such as "METHODS: "


def abstracts(path):
    """Yield the abstracts of a file. In the PubMed format, repeated papers and section labels are dropped."""
    if not os.path.isfile(path):
        sys.exit(f"Cannot find the file {path}.")
    with (gzip.open if path.endswith(".gz") else open)(path, "rt", encoding="utf-8", errors="replace") as f:
        lines = f.read().lstrip("\ufeff").split("\n")
    if not any(l.startswith("PMID- ") for l in lines[:200]):
        yield from (l for l in lines if l.strip())
        return
    seen, pmid, text, field = set(), None, [], ""
    for l in lines + ["PMID- end"]:
        if l[4:6] == "- ":
            field = l[:4].strip()
            if field == "PMID":
                if text and pmid not in seen:
                    seen.add(pmid)
                    yield LABEL.sub("", " ".join(text))
                pmid, text = l[6:].strip(), []
            elif field == "AB":
                text.append(l[6:].strip())
        elif field == "AB" and l.startswith("      "):
            text.append(l.strip())


def count(path):
    """In how many abstracts does each word occur, and how many abstracts are there?"""
    n, seen_in = 0, collections.Counter()
    for a in abstracts(path):
        n += 1
        seen_in.update(set(WORD.findall(a.lower())))
    if not n:
        sys.exit(f"No abstracts found in {path}.")
    return seen_in, n


def build(older, newer, leave_out=(), size=200):
    """Return the chosen words with their old and new share, the number of words that met the rule, and both file sizes."""
    (before, n0), (now, n1) = count(older), count(newer)
    skip, rows = ABOUT_AI | set(leave_out), []
    for w, c in now.items():
        q, p = before.get(w, 0) / n0, c / n1
        if c >= MIN_ABSTRACTS and w.isalpha() and w not in skip and p - q >= MIN_GROWTH and (q == 0 or p / q >= MIN_RATIO):
            rows.append((p - q, w, q, p))
    rows.sort(reverse=True)
    return [(w, q, p) for _, w, q, p in rows[:size]], len(rows), n0, n1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("older", help="file with abstracts of the year before")
    p.add_argument("newer", help="file with abstracts of the newest year")
    p.add_argument("--leave-out", nargs="+", default=[], metavar="LIST", help="earlier word lists whose words are not used again")
    p.add_argument("--size", type=int, default=200, help="largest number of words on the list (default: 200)")
    p.add_argument("--out", default="new_word_list.txt", help="file for the new list (default: new_word_list.txt)")
    a = p.parse_args()
    if os.path.abspath(a.older) == os.path.abspath(a.newer):
        sys.exit("Both files are the same. Give one file for the year before and one for the newest year.")
    if os.path.exists(a.out):
        sys.exit(f"The file {a.out} already exists. Choose another name with --out.")
    old = []
    if a.leave_out:
        from check_word_list import read_words  # the checking program knows how to read a list
        old = [w for f in a.leave_out for w in read_words(f)]
    words, met, n0, n1 = build(a.older, a.newer, old, a.size)
    print(f"\n{n0:,} abstracts of the year before, {n1:,} of the newest year")
    print(f"{met:,} words meet the rule; the {len(words)} with the largest growth form the list")
    if not words:
        sys.exit("No list was written. The files may be too small, or the years may be too similar.")
    print(f"\n{'Word':22s}{'Year before':>12s}{'Newest year':>13s}")
    for w, q, r in words[:10]:
        print(f"{w:22s}{100 * q:11.2f}%{100 * r:12.2f}%")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(f"# Words that became more common from {os.path.basename(a.older)} to {os.path.basename(a.newer)}, "
                f"{n0} and {n1} abstracts\n" + "\n".join(w for w, _, _ in words) + "\n")
    print(f"\nAll {len(words)} words are in {a.out}.")
    if min(n0, n1) < ENOUGH:
        print(f"Caution: use at least {ENOUGH:,} abstracts per year, from all months. Smaller samples gave weaker lists in our tests.")
    print(f"Next step: python3 check_word_list.py {a.out}\n")


if __name__ == "__main__":
    main()
