# Lists of AI words: programs, tested lists, data and code, 2014–2026

Data and scripts of a study of 667 pairs of biomedical authors. In each pair, one author published a paper that states that
AI helped with the writing, and the other published a similar paper without such a statement. Both are also compared with
their own abstracts from before ChatGPT. The manuscript itself is not part of this package.

## Does your list of AI words still work?
Lists of "AI words" such as *delve* go out of date. The folder [`wordlist_check/`](wordlist_check/README.md) holds two
small programs, 13 tested word lists and a guide:
```
python3 wordlist_check/check_word_list.py my_words.txt          # does this list still work? (a few seconds)
python3 wordlist_check/build_word_list.py older.txt newer.txt   # build a new list from two files of abstracts
```
A list can help to compare groups of papers. It must never be used to judge a single paper or author.

## Contents
| Folder | What it holds |
|---|---|
| `wordlist_check/` | Two programs that build and check word lists, 13 tested lists, and word counts of the 44,079 abstracts of the 667 pairs |
| `pilot/` | Preliminary study: scripts and results, author names removed |
| `marker_list/` | How the word lists were built: original list `marker_list_v1.json` (SHA-256 `84984ef3…8ad2b9e4`), candidates, coding rule, identifiers of the 218,895 random abstracts of 2019–22 and 2024–25 and the 50,274 of 2026, renewed, yearly and published lists |
| `experiment/` | Data collection (`e1`–`e4`, `e8`, `e9`), audits (`audit_v2.json`, `replication_audit.json`), the replication plan written before collection (`replication_plan.md`), the analyses (`e10_revision.py` to `e15d_new_sample.py`), a manifest of all 51,268 analysed texts (`texts_manifest.csv.gz`) and every numerical output (`*_results.json`, `practical_*.json`) |
| `paper/` | Scripts only: `make_figures.py` draws all figures and `make_tables.py` writes all tables from the results |
| `rehydrate.py` | Re-fetches the abstracts that cannot be redistributed and verifies each against its SHA-256 |

## Reproduce
1. **Inspect (no software needed).** The results are in `experiment/*_results.json` and `experiment/practical_*.json`.
2. **Recompute everything from identifiers** (Python 3.13, about 1–2 hours, internet access):
   ```
   pip install -r requirements.txt
   python3 rehydrate.py               # rebuilds the abstract datasets and both PubMed corpora; writes rehydration_report.json
   bash experiment/run_revision.sh    # word lists, all results, tables (paper/tables/) and figures (paper/figures/)
   ```
   `rehydration_report.json` lists how many texts match the recorded hash. A few may differ if OpenAlex or PubMed
   corrected an abstract since October 2026; the analysis then uses the current text.
3. **Re-collect from scratch** with `experiment/e1_disclosers.py` … `e4_dataset.py`, `e8_verify.py` and
   `e9_replication.py` (see each script's docstring). Results will differ slightly because the databases change.

An OpenAlex API key (free) raises the daily request limit: put `OPENALEX_API_KEY=...` in `experiment/.env`.

## What is not included, and why
- **The manuscript**, which is unpublished.
- **Abstract and full texts**, which are under publisher copyright. Every text is identified (OpenAlex work ID or
  PMID) and hashed, and `rehydrate.py` restores them.
- **Author names and ORCIDs**. OpenAlex author and work IDs are kept because the matching depends on them. The
  pilot-author exclusion in the lexicon derivation uses `marker_list/pilot_author_pmids.txt` instead of names, with
  identical results.
- **API caches, logs and keys.**

## Licences
Code: MIT (`LICENSE`). Data created for this study: CC BY 4.0. Quoted disclosure sentences remain under their articles'
licences (`LICENSE-DATA.md`). Verify file integrity with `shasum -a 256 -c CHECKSUMS.sha256`.
