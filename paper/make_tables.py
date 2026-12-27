"""Write every generated table of the manuscript (tables/tab_*.tex) in plain language from the saved results. Runs after
the analyses e10-e15; nothing is estimated here."""
import csv, hashlib, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(ROOT, "..", "experiment")
load = lambda f: json.load(open(os.path.join(EXP, f)))
R, I, X, P = load("revision_results.json"), load("impact_results.json"), load("extensions_results.json"), load("practical_results.json")
WEAK = 0.5  # same rule as wordlist_check/check_word_list.py


def n(x, d=2):
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = f"{0:.{d}f}"
    return s.replace("-", "$-$")


def ci(e, d=2):
    return f"{n(e['b'], d)} ({n(e['lo'], d)} to {n(e['hi'], d)})"


def p(v):
    return "$<$0.001" if v < 0.001 else f"{v:.3f}" if v < 0.1 else f"{v:.2f}"


def reading(e):
    return "separates" if e["lo"] > 0 else "wrong way" if e["hi"] < 0 else "no signal" if e["hi"] < WEAK else "unclear"


def write(name, lines):
    os.makedirs(os.path.join(ROOT, "tables"), exist_ok=True)
    open(os.path.join(ROOT, "tables", name + ".tex"), "w").write("\n".join(lines))


MEASURE = {"mwi": "Original word list", "sent_len": "Sentence length", "sent_sd": "Variation in sentence length",
           "mtld": "Vocabulary variety", "flesch": "Reading ease", "drift": "Shift in small words"}


def lists():
    """Main table: every list tested, with its gap in both years and what the check says for 2026."""
    G = P["gaps"]
    N = {k: v["n_words"] for k, v in P["lists"].items()}
    rows = [("\\multicolumn{6}{@{}l}{\\emph{Lists built for this study}}", None),
            ("Original list, checked by hand", "original", "abstracts of 2024 and 2025"),
            ("Renewed list, checked by hand", "renewed", "rise from 2025 to 2026"),
            ("2024 list, automatic", "V2024", "abstracts of 2024"),
            ("2025 list, automatic", "V2025", "rise from 2024 to 2025"),
            ("Early-2026 list, automatic", "V2026a", "rise from 2025 to Jan--May 2026"),
            ("\\addlinespace\\multicolumn{6}{@{}l}{\\emph{Lists printed in published papers}}", None),
            ("\\citet{juzek2025delve}", "juzek21", "abstracts of 2020 and 2024; AI text"),
            ("\\citet{kousha2025how}", "kousha12", "earlier studies; Scopus, 2024--25"),
            ("\\citet{thelwall2026have}", "thelwall80", "earlier studies; AI suggestions"),
            ("\\citet{kobak2025delving}, common words", "kobak10", "abstracts of 2024"),
            ("\\citet{liang2024mapping}", "liang4", "computer-science papers; AI text"),
            ("\\citet{liang2024monitoring}", "liang200", "peer reviews of 2023--24; AI text"),
            ("\\citet{geng2025coevolution}", "geng8", "arXiv abstracts; AI text"),
            ("\\citet{gray2024contamination}", "gray24", "words of \\citet{liang2024monitoring}")]
    assert {r[1] for r in rows if r[1]} == set(G)
    L = ["\\begin{tabularx}{\\textwidth}{@{}P{4.0cm} r L P{2.7cm} P{3.0cm} P{1.45cm}@{}}", "\\toprule",
         "Word list & Words & Built from & Gap, papers of 2024--25 & Gap, papers of 2026 & In 2026 \\\\", "\\midrule"]
    for r in rows:
        if r[1] is None:
            L.append(r[0] + " \\\\"); continue
        a, b = G[r[1]]["sd"]["2024-25"], G[r[1]]["sd"]["2026"]
        L.append(f"{r[0]} & {N[r[1]]} & {r[2]} & {ci(a)} & {ci(b)} & {reading(b)} \\\\")
    write("tab_lists", L + ["\\bottomrule", "\\end{tabularx}"])


def periods():
    """Gap of every list in each publication period, and its yearly trend."""
    G = P["gaps"]
    per = ["2024", "2025 H1", "2025 H2", "2026 Q1", "2026 Q2", "2026 Q3–Q4"]
    head = ["2024"] + [f"\\shortstack{{{y}\\\\{m}}}" for y, m in
                       (("2025", "Jan--Jun"), ("2025", "Jul--Dec"), ("2026", "Jan--Mar"), ("2026", "Apr--Jun"), ("2026", "from Jul"))]
    lab = [("original", "Original list"), ("renewed", "Renewed list"), ("V2024", "2024 list"), ("V2025", "2025 list"),
           ("V2026a", "Early-2026 list"), ("juzek21", "Juzek and Ward"), ("kousha12", "Kousha and Thelwall"),
           ("thelwall80", "Thelwall and Kousha"), ("kobak10", "Kobak et al."), ("liang4", "Liang et al., 4 words"),
           ("liang200", "Liang et al., 200 words"), ("geng8", "Geng and Trotta"), ("gray24", "Gray")]
    assert {k for k, _ in lab} == set(G)
    L = ["\\begin{tabular}{@{}l" + "c" * 7 + "@{}}", "\\toprule", "Word list & " + " & ".join(head) + " & \\shortstack{Change\\\\per year} \\\\", "\\midrule",
         "Pairs & " + " & ".join(str(G["original"]["sd"][q]["n_pairs"]) for q in per) + " & \\\\ \\addlinespace"]
    two = lambda e: f"\\shortstack{{{n(e['b'])}\\\\{{\\fontsize{{6}}{{7}}\\selectfont ({n(e['lo'])} to {n(e['hi'])})}}}}"
    for k, l in lab:
        g = G[k]["sd"]
        L.append(f"{l} & " + " & ".join(two(g[q]) for q in per) + f" & {two(g['trend'])} \\\\[2pt]")
    write("tab_periods", L + ["\\bottomrule", "\\end{tabular}"])


def main_estimates():
    M = R["main"]; S = R["secondary_robustness"]
    L = ["\\begin{tabular}{@{}lcccc@{}}", "\\toprule", " & \\multicolumn{2}{c}{All pairs} & \\multicolumn{2}{c}{Both papers are research articles} \\\\",
         "\\cmidrule(lr){2-3}\\cmidrule(l){4-5}", "Measure & Papers of 2024--25 & Papers of 2026 & Papers of 2024--25 & Papers of 2026 \\\\", "\\midrule"]
    a, r = S["all"], S["research_articles"]
    L.append("Pairs & " + " & ".join(str(q[c]["mwi"]["n_pairs"]) for q in (a, r) for c in ("2024-25", "2026")) + " \\\\ \\addlinespace")
    L.append("\\multicolumn{5}{@{}l}{\\emph{Check before ChatGPT: difference between the groups in 2014--16 (should be near 0)}} \\\\")
    L.append(f"{MEASURE['mwi']} & {ci(M['2024-25']['mwi']['d_w1'])} & {ci(M['2026']['mwi']['d_w1'])} & & \\\\ \\addlinespace")
    L.append("\\multicolumn{5}{@{}l}{\\emph{Gap}} \\\\")
    for y, l in MEASURE.items():
        L.append(f"{l} & " + " & ".join(ci(q[c][y]) for q in (a, r) for c in ("2024-25", "2026")) + " \\\\")
    write("tab_es", L + ["\\bottomrule", "\\end{tabular}"])


def robustness():
    lab = {"Main specification": "Main calculation", "Pair-clustered SEs": "Uncertainty calculated by pair",
           "+ Pair $\\times$ wave fixed effects": "Compared strictly within pairs",
           "+ English-country $\\times$ wave": "Allowing for English-speaking countries", "Unweighted": "Every abstract counts equally",
           "Excl.\\ second-pass matches": "Without the pairs matched in the second round",
           "Excl.\\ non-LLM tools only": "Without authors who named only other tools, such as Grammarly",
           "Excl.\\ ambiguous disclosures": "Without the two unclear statements",
           "Controls screened in full text": "Only comparison papers checked in full text",
           "Both index papers research articles": "Only pairs of research articles",
           "Top-5 markers dropped": "List without its five most frequent words", "Strict lexicon (88 words)": "Stricter list: only words at least twice as common as expected (88 words)",
           "Polysemous forms dropped (21 words)": "List without 21 words that have everyday meanings",
           "All 347 candidates (no coder)": "All 347 candidate words, no hand check",
           "Winsorised MWI (1st/99th pct.)": "With extreme values limited",
           "First-authored pre-period texts": "Only earlier abstracts written as first author"}
    L = ["\\begin{tabularx}{\\textwidth}{@{}L r c c@{}}", "\\toprule", "Calculation & Pairs & Gap, papers of 2024--25 & Gap, papers of 2026 \\\\", "\\midrule"]
    for k, v in R["robustness"].items():
        name = lab.get(k) or ("General words according to the second sorting (236 words)" if k.startswith("Style words per human") else None)
        assert name, k
        L.append(f"{name} & {v['pooled']['n_pairs']} & {ci(v['2024-25'])} & {ci(v['2026'])} \\\\")
    write("tab_robust", L + ["\\bottomrule", "\\end{tabularx}"])


def transfer():
    T = I["transfer"]
    a = lambda e: f"{100 * e['auc']:.0f}\\% ({100 * e['lo']:.0f} to {100 * e['hi']:.0f})"
    rows = [("text", "Words of the abstract"), ("text_minus_own_baseline", "Words, compared with the author's earlier abstracts")]
    rows.append(([k for k in T if k not in ("text", "text_minus_own_baseline")][0], "Five style measures, compared with the author's earlier abstracts"))
    L = ["\\begin{tabularx}{\\textwidth}{@{}L c c c c@{}}", "\\toprule",
         " & \\multicolumn{2}{c}{Trained on papers of 2024--25} & \\multicolumn{2}{c}{Trained on papers of 2026} \\\\",
         "\\cmidrule(lr){2-3}\\cmidrule(l){4-5}", "What the detector looks at & Same period & Papers of 2026 & Same period & Papers of 2024--25 \\\\", "\\midrule"]
    for k, l in rows:
        t = T[k]
        for a_, b_ in (("2024-25", "2026"), ("2026", "2024-25")):  # text: every detector is worse on papers of the other period
            assert t[f"{a_}->{b_}"]["auc"] < t[f"{a_}->{a_}"]["auc"], k
        L.append(f"{l} & {a(t['2024-25->2024-25'])} & {a(t['2024-25->2026'])} & {a(t['2026->2026'])} & {a(t['2026->2024-25'])} \\\\")
    write("tab_transfer", L + ["\\bottomrule", "\\end{tabularx}"])


def screening():
    S = P["screening"]
    f = lambda e, g: f"{e[f'flagged_{g}']:.0f}\\% ({e[f'ci_{g}'][0]:.0f} to {e[f'ci_{g}'][1]:.0f})"
    L = ["\\begin{tabularx}{\\textwidth}{@{}L c c c c@{}}", "\\toprule",
         " & \\multicolumn{2}{c}{Limit set to flag 10\\%} & \\multicolumn{2}{c}{Limit set to flag 5\\%} \\\\", "\\cmidrule(lr){2-3}\\cmidrule(l){4-5}",
         "List and papers & AI help disclosed & No disclosure & AI help disclosed & No disclosure \\\\", "\\midrule"]
    for l, k in (("Original list, papers of 2024--25", "original list, cut-off set on 2024-25 | 2024-25"),
                 ("Original list with the same limit, papers of 2026", "original list, cut-off set on 2024-25 | 2026"),
                 ("Renewed list, papers of 2026", "renewed list, cut-off set on 2026 | 2026")):
        L.append(f"{l} & " + " & ".join(f(S[f"{k} | {q}%"], g) for q in (10, 5) for g in ("disclosing", "comparison")) + " \\\\")
    write("tab_screen", L + ["\\bottomrule", "\\end{tabularx}"])


def generation():
    S = X["study1"]
    lab = {"older": "Model released in 2024 or earlier", "newer": "Model released in 2025--26", "unspecified": "No version named"}
    L = ["\\begin{tabular}{@{}lccc@{}}", "\\toprule", "AI model named in the statement & Pairs & Original list & Words rising 2025--26 \\\\", "\\midrule"]
    for scope, t in (("all", "All papers"), ("2026_only", "Papers of 2026 only")):
        L.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{{t}}}}} \\\\")
        for g, l in lab.items():
            e = S[scope][g]
            L.append(f"{l} & {e['mwi']['n_pairs']} & {ci(e['mwi'])} & {ci(e['rising'])} \\\\")
        d = S[scope]["newer_minus_older"]
        L.append(f"Difference, newer minus older & & {ci(d['mwi'])} & {ci(d['rising'])} \\\\" + (" \\addlinespace" if scope == "all" else ""))
    d = S["newer_minus_older_period_adjusted"]
    L.append(f"\\addlinespace Difference at equal publication date & & {ci(d['mwi'])} & {ci(d['rising'])} \\\\")
    write("tab_generation", L + ["\\bottomrule", "\\end{tabular}"])


def share():
    """Gap in the share of abstracts that contain at least one listed word (promised in Amendment 3, C)."""
    G, PUB = P["gaps"], list(P["published"])
    lab = [("original", "Original list"), ("renewed", "Renewed list"), ("V2024", "2024 list"), ("V2025", "2025 list"), ("V2026a", "Early-2026 list"),
           ("juzek21", "Juzek and Ward"), ("kousha12", "Kousha and Thelwall"), ("thelwall80", "Thelwall and Kousha"), ("kobak10", "Kobak et al."),
           ("liang4", "Liang et al., 4 words"), ("liang200", "Liang et al., 200 words"), ("geng8", "Geng and Trotta"), ("gray24", "Gray")]
    assert {k for k, _ in lab} == set(G)
    assert all(G[k]["share"]["2026"]["b"] < G[k]["share"]["2024-25"]["b"] for k in PUB)   # text: all published lists weakened
    assert [k for k in PUB if G[k]["share"]["2026"]["lo"] > 0] == ["kobak10"]             # text: one still works in 2026
    L = ["\\begin{tabular}{@{}lcc@{}}", "\\toprule", "Word list & Papers of 2024--25 & Papers of 2026 \\\\", "\\midrule"]
    L += [f"{n} & {ci(G[k]['share']['2024-25'], 1)} & {ci(G[k]['share']['2026'], 1)} \\\\" for k, n in lab]
    write("tab_share", L + ["\\bottomrule", "\\end{tabular}"])


def sampling():
    """The 2025 list built from other random abstracts (Amendment 5)."""
    S, V = load("practical_sampling.json"), json.load(open(os.path.join(ROOT, "..", "marker_list", "vintage_lists.json")))
    row = lambda a, k, same, gap: f"{a} & {k:,} & {same} & {gap} \\\\"
    L = ["\\begin{tabular}{@{}lrrc@{}}", "\\toprule", " & Abstracts & Shared & \\\\", "Source of the abstracts & of 2025 & words & Gap in 2026 \\\\", "\\midrule",
         "\\multicolumn{4}{@{}l}{\\emph{One list, with its 95\\% interval}} \\\\",
         row("First half (our 2025 list)", V["n_abstracts"]["2025"], len(V["V2025"]["words"]), ci(P["gaps"]["V2025"]["sd"]["2026"])),
         row("Second half", S["n_abstracts"]["V2025"], S["lists"]["V2025"]["shared_with_paper"], ci(S["gaps"]["V2025"]["2026"]))]
    L += [row(a[0].upper() + a[1:], e["n_newer"], e["shared_with_paper"], ci(e)) for a, e in S["part"].items()]
    L += ["\\addlinespace", "\\multicolumn{4}{@{}l}{\\emph{Median of 50 random draws, with the middle 90\\%}} \\\\"]
    for a, e in sorted(S["size"].items(), key=lambda x: -int(x[0])):
        L.append(row(f"{int(a):,} per year", int(a), f"{e['shared_median']:.0f}", f"{n(e['gap_median'])} ({n(e['p5'])} to {n(e['p95'])})"))
    write("tab_sampling", L + ["\\bottomrule", "\\end{tabular}"])


def tool():
    """The answer of the checking program for the original list, taken from a run of the program itself."""
    folder = os.path.join(ROOT, "..", "wordlist_check")
    out = subprocess.run([sys.executable, "check_word_list.py", "lists/original_2024-25.txt"], cwd=folder, capture_output=True,
                         text=True, check=True).stdout
    num = r"(-?\d+\.\d\d)"
    rows = re.findall(rf"^(.+?)\s{{2,}}(\d+)\s+{num} \(\s*{num} to\s+{num}\)\s+(\S.*?)$", out, re.M)
    assert len(rows) == 8, out
    G = P["gaps"]["original"]["sd"]
    for r, k in zip(rows, ["2024", "2025 H1", "2025 H2", "2026 Q1", "2026 Q2", "2026 Q3–Q4", "2024-25", "2026"]):
        assert int(r[1]) == G[k]["n_pairs"] and all(abs(float(r[2 + i]) - G[k][q]) < 0.0051 for i, q in enumerate(("b", "lo", "hi"))), (r, G[k])
    assert rows[2][5] == "separates" and rows[5][5] == "no signal"  # the advice in the text: fine for 2025, renew for summer 2026
    L = ["\\begin{tabular}{@{}lrcl@{}}", "\\toprule", "Papers published & Pairs & Gap in SD (95\\% interval) & Verdict \\\\", "\\midrule"]
    m = lambda x: x.replace("-", "$-$")
    for i, (name, pairs, b, lo, hi, verdict) in enumerate(rows):
        if i == 6:
            L.append("\\addlinespace")
        name = re.sub(r"(?<=[a-z])-(?=[A-Z])", "--", name).replace("2024-25", "2024--25")
        L.append(f"{name} & {pairs} & {m(b)} ({m(lo)} to {m(hi)}) & {verdict.replace(' (too few pairs)', '')} \\\\")
    write("tab_tool", L + ["\\bottomrule", "\\end{tabular}"])


def printed_lists():
    """The two lists that were checked by hand, printed in full. The original list never changes: its fingerprint is checked."""
    marker = os.path.join(ROOT, "..", "marker_list")
    box = lambda rows: ["\\begin{tabularx}{\\textwidth}{@{}L@{}}", "\\toprule"] + rows + ["\\bottomrule", "\\end{tabularx}"]
    first = json.load(open(os.path.join(marker, "marker_list_v1.json")))
    words = sorted(first["words"])
    code = hashlib.sha256("\n".join(words).encode()).hexdigest()
    assert len(set(words)) == 187 and code == first["sha256_of_sorted_words"]
    write("tab_original", box([", ".join(words) + " \\\\", "\\midrule",
                               "Digital fingerprint (SHA-256 of the sorted list), with which readers can check that they use exactly this "
                               f"list: \\texttt{{{code}}} \\\\"]))
    sheet = sorted(csv.DictReader(open(os.path.join(marker, "rising2026_style_classification.csv"))), key=lambda r: int(r["rank"]))
    words = [r["word"] for r in sheet if r["human_decision"] == "style"][:187]
    shipped = open(os.path.join(ROOT, "..", "wordlist_check", "lists", "renewed_2025-26.txt")).read()
    assert len(set(words)) == 187 and set(words) == {w.strip() for w in shipped.splitlines() if w.strip() and not w.startswith("#")}
    write("tab_renewed", box([", ".join(sorted(words)) + " \\\\"]))


if __name__ == "__main__":
    for f in (lists, periods, main_estimates, robustness, transfer, screening, generation, share, sampling, tool, printed_lists):
        f()
    print("tables written:", sorted(os.listdir(os.path.join(ROOT, "tables"))))
