"""E14 (exploratory, round-4 revision): a fairer test of the refreshed lexicon.

The 2025-26 rising-word lexicon (1,034 forms, no coder) is five times larger than the frozen lexicon (187 hand-filtered
style words) and contains topical and formatting words. Here it is replaced by lists of the frozen lexicon's size:

  style187  the 187 style words with the largest 2025->2026 rise, classified by the frozen lexicon's written rule
            (marker_list/classify_rule.md) in rank order; sheet: marker_list/rising2026_style_classification.csv.
            The author's decision (column human_decision) defines the list; the AI-assisted first pass (decision,
            in_style187) is kept as style187_ai for sensitivity
  top187    the 187 rising words with the largest rise, no classification (coder-free)

Each is analysed exactly as the full rising list: discloser excess (beta3) by cohort and sample, pre-LLM placebo,
linear trend in years since January 2024, and 200 frequency-matched random lexicons for 2026 papers.
Light computation on data already on disk (no network). Writes refresh_style_results.json."""
import csv, json

import numpy as np

import e10_revision as E
import e11_impact as I

N = 187


def lists():
    L26 = json.load(open("../marker_list/lexicon_2026.json"))
    ranked = [r["word"] for r in csv.DictReader(open("../marker_list/rising2026_ranked.csv"))]
    sheet = list(csv.DictReader(open("../marker_list/rising2026_style_classification.csv")))
    style_ai = [r["word"] for r in sheet if r["in_style187"] == "1"]  # AI-assisted classification, first 187 style words
    # human decisions (author's check of every row) define the main list when the sheet has been filled in
    human = [r["word"] for r in sorted(sheet, key=lambda r: int(r["rank"])) if r.get("human_decision") == "style"]
    style = human[:N] if len(human) >= N else style_ai
    assert len(style) == N and len(style_ai) == N and len(ranked) == len(L26["rising_2026"])
    frozen = json.load(open("../marker_list/marker_list_v1.json"))["words"]
    return {"rising_all": L26["rising_2026"], "style187": style, "style187_ai": style_ai, "top187": ranked[:N]}, frozen, sheet


def agreement(sheet):
    """Agreement and Cohen's kappa between the AI-assisted decision and the human decision, style vs content."""
    rows = [r for r in sheet if r.get("human_decision") in ("style", "content")]
    if not rows:
        return None
    ai = [r["decision"] == "style" for r in rows]
    hu = [r["human_decision"] == "style" for r in rows]
    po = np.mean([a == h for a, h in zip(ai, hu)])
    pa, ph = np.mean(ai), np.mean(hu)
    pe = pa * ph + (1 - pa) * (1 - ph)
    return {"n": len(rows), "agreement": float(po), "kappa": float((po - pe) / (1 - pe)),
            "ai_to_human_style": [r["word"] for r, a, h in zip(rows, ai, hu) if h and not a],
            "ai_to_human_content": [r["word"] for r, a, h in zip(rows, ai, hu) if a and not h],
            "n_human_style": int(sum(hu))}


def main():
    L, frozen, sheet = lists()
    df = I.load()
    df["mwi_check_z"] = df["mwi_z"]
    for k, ws in L.items():
        df[k] = E.lex_rate(df, ws)
        df[k + "_z"] = I.zscore_on_main(df, k)
    out = {"n_words": {k: len(v) for k, v in L.items()}, "n_frozen": len(frozen),
           "overlap_style187_frozen": len(set(L["style187"]) & set(frozen)),
           "sheet": {"n_classified": len(sheet), "n_style": sum(r["decision"] == "style" for r in sheet)},
           "human_check": agreement(sheet), "overlap_style187_human_ai": len(set(L["style187"]) & set(L["style187_ai"])),
           "examples_style187": L["style187"][:12], "estimates": {}, "trend": {}, "placebo_2026": {}}
    samples = {"main": df[df["sample"] == "main"], "rep2425": df[df["sample"] == "rep2425"],
               "rep2026": df[df["sample"] == "rep2026"], "all": df}
    for k in ["mwi"] + list(L):
        y = k + "_z"
        out["estimates"][k] = {}
        for sn, s in samples.items():
            for c in ("2024-25", "2026"):
                sc = s[s["cohort"] == c]
                if sc.empty:
                    continue
                e = E.fit(sc, y)
                out["estimates"][k][f"{sn} {c}"] = e["d_w3"] | {"n_pairs": int(sc.pair.nunique()), "b1": e["d_w1"]["b"],
                                                               "b1_lo": e["d_w1"]["lo"], "b1_hi": e["d_w1"]["hi"]}
        out["trend"][k] = I.trend_fit(df, y)
    for k in ("style187", "style187_ai", "top187"):
        out["placebo_2026"][k] = I.rising_placebo(df, L[k])
    json.dump(out, open("refresh_style_results.json", "w"), indent=1, default=float)
    for k, v in out["estimates"].items():
        print(k, {s: (round(e["b"], 2), round(e["lo"], 2), round(e["hi"], 2)) for s, e in v.items()})
    print("trend", {k: (round(v["b"], 2), round(v["lo"], 2), round(v["hi"], 2)) for k, v in out["trend"].items()})
    print("placebo", {k: (round(v["obs_beta3_2026"], 2), round(v["placebo_p95"], 2), v["share_ge_obs"])
                      for k, v in out["placebo_2026"].items()})
    print("overlap with frozen", out["overlap_style187_frozen"])


if __name__ == "__main__":
    main()
