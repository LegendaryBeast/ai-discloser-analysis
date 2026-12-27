#!/bin/bash
# Revision pipeline: from collected data to the compiled manuscript. Data collection (e1-e4, e8, e9, m5) is separate
# because it needs network access and API budget; see ../paper/README.md.
set -e
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"

cd "$DIR/../marker_list"
echo "[$(date)] M6: 2026 refresh lexicon"
python3 m6_lexicon2026.py

cd "$DIR"
for s in "" 2026; do  # rebuild a replication dataset from its saved state only if it is missing and the state still
    # holds abstracts (in the public release the datasets come from ../rehydrate.py instead)
    if [ ! -f "replication${s}_dataset.csv" ] && [ -f "replication${s}_state.json" ] && grep -q '"abstract"' "replication${s}_state.json"; then
        python3 -c "import json, sys; sys.argv=['e9', '${s:-2024-25}']; import e9_replication as e; e.build_dataset(json.load(open(e.STATE))['pairs'])"
    fi
done
echo "[$(date)] E10: all estimates and tables"
python3 e10_revision.py > e10.log 2>&1
echo "[$(date)] E11: decay curve, temporal transfer, sensitivity"
python3 e11_impact.py > e11.log 2>&1
echo "[$(date)] E12: model generation and prevalence"
python3 e12_extensions.py > e12.log 2>&1
echo "[$(date)] E13: seasonal benchmark for the forward test"
python3 e13_seasonal.py > e13.log 2>&1
echo "[$(date)] E14: size-matched, style-filtered refresh lexicon"
python3 e14_refresh_style.py > e14.log 2>&1
echo "[$(date)] E15: yearly lists, renewal, published lists, single papers, groups of papers"
python3 e15_practical.py > e15.log 2>&1
python3 e15b_followup.py > e15b.log 2>&1
python3 e15c_group_size.py > e15c.log 2>&1
echo "[$(date)] Programs for users: data, word lists and a test against the results above"
python3 build_benchmark.py > build_benchmark.log 2>&1
echo "[$(date)] E15d: the yearly routine with other random abstracts"
python3 e15d_new_sample.py > e15d.log 2>&1
if [ -f human_check/human_check_results.json ] || ls human_check/*_sheet.csv >/dev/null 2>&1; then
    python3 human_check.py score > /dev/null 2>&1 || true   # agreement, once the sheets are filled in
fi

cd "$DIR/../paper"
echo "[$(date)] Tables, figures (and, where the manuscript is present, numbers.tex and the PDF)"
python3 make_tables.py   # replaces the older table files that e10-e12 write
if [ -f make_numbers.py ] && [ -f main.tex ]; then ALLOW_MISSING=1 python3 make_numbers.py; fi   # manuscript only (not released)
python3 make_figures.py
if [ -f main.tex ]; then latexmk -pdf -interaction=nonstopmode main.tex > /dev/null; fi
echo "[$(date)] Done"
