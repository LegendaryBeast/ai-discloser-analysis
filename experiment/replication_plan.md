# Replication sample: plan fixed before data collection (2026-10-28)

## Why
In the main sample the discloser excess on the marker-word index (MWI) was large for index papers from 2024-25
(beta3 = +1.52 SD, 96 pairs) and absent for 2026 (beta3 = -0.01 SD, 389 pairs). That contrast was found after
looking at the data, and the 2024-25 pairs came almost entirely from one query (ChatGPT-specific phrasing) because the
E1 candidate pool was capped at 2,500 hits per query, newest first. This sample tests the contrast on new pairs drawn
from the complete 2024-25 sampling frame.

## Sampling frame
All open-access PMC records published in 2024 or 2025 matching any of the three E1 disclosure phrasings (no cap), minus
every DOI already in `disclosers.json`. Seeded random order (seed 2029). Disclosure verified in the Europe PMC full text
with the E1 instrument plus two fixes found in the audit: sentences are split only at a full stop followed by a capital
letter (so "GPT-4.1" no longer truncates the sentence), and the purpose terms must appear outside the Elsevier section
heading (so figure-only, code-only and bibliography-only uses are rejected).

## Pairs
Anchor author and eligibility as in E2. Controls as in E3 (same journal, +-120 days, then +-365 days), with three
fixes: no OpenAlex fallback (every control is screened in Europe PMC full text), every author already used as a
discloser or control in the main sample is excluded, and a control whose full text contains an AI-use disclosure is
rejected. Collection stops when the OpenAlex daily budget is spent.

## Hypotheses and analysis (identical model to the main sample, Eq. 1, author-clustered SEs)
- H1: in the replication sample, beta3 on the MWI (z, W2-control scale of the main sample) is > 0. One-sided test,
  alpha = 0.05.
- H2: beta3 (replication, 2024-25) exceeds beta3 (main sample, 2026). Tested as the cohort interaction in a pooled model
  of the replication pairs and the main-sample 2026 pairs. One-sided, alpha = 0.05.
- Placebo beta1 is reported with a TOST equivalence test at +-0.10 SD.
No other outcome is treated as confirmatory.

## Amendment 1 (2026-10-28, written before any 2026 replication data were collected)
H2 as stated reuses the main-sample 2026 pairs, whose frame was capped and newest-first. To make the cohort contrast
independent of the exploratory sample, a second replication sample is drawn from the complete 2026 frame (every
open-access PMC paper from January to October 2026 matching any of the three phrasings, harvested month by month so
that no cap applies), with the same verification, matching and exclusion rules (seed 2031). No author from the main
sample or the 2024-25 replication sample is reused.
- H3: beta3 (2024-25 replication) exceeds beta3 (2026 replication). Tested as the cohort interaction in a pooled model
  of the two replication samples. One-sided, alpha = 0.05.
- The 2026 replication beta3 is reported with its 95% CI and a TOST against +-0.25 SD (no direction is hypothesised).
H1 and H2 are reported as originally specified.

## Stopping rule (recorded 2026-10-28 15:24 local time, before any replication outcome was examined)
Collection is limited by time, not by results. The 2024-25 sample stops at 125 collected pairs. The 2026 sample stops
at 110 collected pairs or at 17:30 local time on 2026-10-28, whichever comes first. No replication estimate is computed
before both samples have stopped.

## Amendment 2 (recorded 2026-10-28 15:32 local time, before any estimate with a 2026 lexicon was computed)
Exploratory lexicon-refresh test. A coder-free lexicon of 2026 excess words relative to the 2021-22 extrapolation
(M2 rule) admitted 1,721 forms dominated by topical drift over the four-year horizon, so it is not used. Instead,
'rising_2026' = word forms whose document frequency rose from 2025 (M1 derivation half) to 2026 (M5, even PMIDs,
index papers excluded) by ratio >= 1.5 and gap >= 0.0005, in >= 30 documents, excluding all 347 version-1 candidates
and AI-topic words. Prediction if the v1 lexicon aged: beta3 on rising_2026 > 0 in the 2026 cohort (main and
replication). This test is exploratory and is reported as such.

## Amendment 3 (recorded 2026-12-27 00:21 local time, before any estimate described here was computed)
Exploratory analyses that turn the finding into advice for people who use word lists. Everything uses data already on
disk; no new papers are collected. All 667 pairs are pooled, dates are the first online publication date, the model is
Eq. 1 with author-clustered errors, and each list is scaled to the 2019-21 abstracts of the main-sample comparison
authors, as before. Whatever comes out is reported, including results that weaken the paper.

A. Lists built in different years ("vintages"). One rule for all, no coder: on the derivation half (even PMIDs), word
   forms (letters only) whose share of abstracts rose by a ratio >= 1.5 and a gap >= 0.0005, in >= 30 abstracts;
   AI-topic words, pilot authors and every study paper of all samples removed; the 187 with the largest gap are kept;
   words already in an earlier vintage are not reused.
     V2024  = 2024 against the value expected from the 2021-22 trend (the M2 rule for one year)
     V2025  = 2025 against 2024
     V2026a = the first five sampled days of 2026 (13 January - 11 May) against 2025
   Reported: the disclosure gap of each vintage in each of the six publication periods.
   Prediction: each vintage works best in or just after the year it was built from and weakens afterwards.
B. Renewal routine, using only what a user could have known at the time. Papers published in 2025 are scored with
   V2024, papers of 1 January - 11 May 2026 with V2025, and papers after 11 May 2026 with V2026a. Compared with never
   renewing (V2024 for every paper) on the same pairs. Prediction: the routine keeps a positive gap in 2026; the
   never-renewed list does not.
C. Published lists. Every list of LLM words that can be read in full in the text of a paper cited in the manuscript is
   tested as printed (gap by cohort, by period, and trend). Lists shown only as an image are not used.
   Because short lists are often absent from an abstract, the gap in the share of abstracts with at least one listed
   word is reported next to the rate per 1,000 words.
D. Screening single papers. A cut-off on the rate per 1,000 words in the recent abstract is set so that 10% of the
   2024-25 comparison papers are flagged; the share of disclosing and comparison papers flagged is reported for
   2024-25 and for 2026 with the same cut-off. The same is done for the renewed 2025-26 list with a cut-off set on the
   2026 comparison papers. A 5% version goes to the appendix. 95% intervals: 2,000 pair-bootstrap samples.
E. Planned test left out of earlier drafts: Amendment 1 promised a TOST of the 2026 replication gap against +-0.25 SD.
   It was computed on 2026-10-28 (p = 0.35, not equivalent) but not reported in the manuscript. It will be reported.

## Amendment 4 (recorded 2026-12-27 01:19 local time, before the estimate described here was computed)
Post hoc: chosen after the results of Amendment 3 were known. It answers a user's question: a list cannot judge one
paper, but how many papers are enough?
F. Group size. Only the recent abstracts are used, as a user would do (no earlier writing of the authors). For each of
   n = 1, 2, 5, 10, 25, 50, 100 and 200 papers per group, n disclosing and n comparison papers are drawn at random, with
   replacement and independently of each other, 20,000 times (seed 20261227). Reported: the share of draws in which the
   disclosing group has the higher average rate of listed words (ties count half). Lists and papers: original list on
   2024-25 papers, original list on 2026 papers, renewed list on 2026 papers, and the automatic 2025 list on 2026 papers.
   Also reported: the smallest n of the list above with at least 95% of draws in the right direction.
   Prediction: the two newer lists pass 95% for 2026 papers with at most 100 papers per group; the original list does
   not pass 95% for 2026 papers at any n.

Note to Amendment 3 C (added 2026-12-27 01:33): three more lists fall under the rule of section C and were added after
the results of the first five lists had been seen: Kousha and Thelwall (12 terms, 37 forms) and Thelwall and Kousha (79 of 80
terms), whose papers had not been read in full before, and Geng and Trotta (eight words). No list was left out because of its
result. The lists of Holzwarth et al., Siler, Botes et al. and Berni et al. are not printed in the paper or could not be accessed.

## Amendment 5 (recorded 2026-12-27 01:58 local time, before the estimates described here were computed)
Post hoc. A user of the routine will draw other random abstracts than we did. Does the routine still work then?
What was known when this was written: in a trial of the new program build_word_list.py, a 2025 list built from the first
12,000 abstracts of the 2024 and 2025 files (only the first months of both years) gave a gap of 0.26 SD (0.09 to 0.44) in
papers of 2026, less than the 0.81 SD of the list in the paper. This result is the reason for the checks below.
G1. New random abstracts. The whole routine is repeated with the other half of the random abstracts (odd PubMed numbers),
   which was not used for any list. Same rule, same days: a 2024, a 2025 and an early-2026 list of 187 words, without words
   of the earlier lists. Reported: words shared with the lists in the paper, the gap in papers of 2024-25 and 2026, and the
   comparison "renewed on schedule" against "never renewed" of Amendment 3 B. Prediction: the new 2025 and early-2026 lists
   separate the groups in papers of 2026, the new 2024 list does not, and renewal beats never renewing.
G2. Number of abstracts. The 2025 list is built again from 2,000, 5,000, 10,000 and 15,000 abstracts per year, drawn at
   random without replacement from the half that the paper uses, 50 times each (seed 20261227). Reported: number of words on
   the list, median gap in papers of 2026, its 5th and 95th percentile over the draws, and the share of draws in which the
   list separates the groups. Prediction: fewer abstracts give a weaker list.
G3. Part of the year. The 2025 list is built from the abstracts of only one part of both years: sampled days 1-3
   (January to April), 4-7 (April to August) and 8-10 (September to December). Reported: the gap in papers of 2026.
   Prediction: the early part gives the weakest list.
All results are reported, whatever they are. If the routine needs conditions, they are written into the routine table.

Notes to Amendment 5 (added after the calculation): the sampled days 1-3, 4-7 and 8-10 fall into January to mid-April, mid-April
to mid-September and mid-September to December, so the month names in G3 were wrong and are corrected in the script. The
result: all predictions of G1 to G3 held. The routine table now asks for at least 10,000 abstracts per year from all months.

Note of 2026-12-27 (layout only): the manuscript no longer has an appendix. The 5% version of Amendment 3 D is now a table
in the main text (Section 5.8).
