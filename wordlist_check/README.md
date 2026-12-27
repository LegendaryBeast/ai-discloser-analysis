# Does your list of "AI words" still work?

Since ChatGPT appeared, words such as *delve*, *crucial* and *underscore* have become much more common in scientific
papers. Many people count such words to follow how AI is used in writing. But these lists go out of date. This folder
has two small programs:

- `check_word_list.py` tells you whether a list still works.
- `build_word_list.py` builds a new list from abstracts.

You need Python 3.8 or newer. Checking a list also needs `numpy` (`pip install numpy`).

## 1. Check a list (a few seconds)

```
python3 check_word_list.py my_words.txt
```

`my_words.txt` holds your words, one per line. Commas or spaces between the words also work. The answer looks like this:

```
Papers published         Pairs   Gap in SD (95% interval)     Reading
...
All 2024-25 papers         208    1.31 ( 0.90 to  1.71)        separates
All 2026 papers            459    0.04 (-0.19 to  0.28)        no signal
```

The program holds data on 667 pairs of biomedical authors. In each pair, one author published a paper in 2024-26 that
says AI helped with the writing. The other published in the same journal at about the same time, without such a
statement. For both we also have the abstracts that they wrote before ChatGPT.

The **gap** tells how much more your words rose among the authors who disclosed AI help than among the others. Its unit
is the usual spread between single abstracts before ChatGPT (one standard deviation, SD).

| Reading | Meaning | What to do |
|---|---|---|
| separates | The whole 95% interval is above 0 | The list still tells the two groups apart. Use it for this period |
| no signal | The interval includes 0 and stays below 0.5 SD | Renew the list |
| points the wrong way | The whole interval is below 0: disclosing authors now use these words less | Renew the list |
| unclear | The interval is too wide to say | Look at the rows with more pairs |

## 2. Build or renew a list

You need two files of random abstracts: one of the newest year and one of the year before.

1. Search [PubMed](https://pubmed.ncbi.nlm.nih.gov) for the papers that were added on one day, for example
   `2026/03/17[edat] AND hasabstract AND english[la] AND journal article[pt]`
2. Save all results in the format "PubMed". This gives a text file.
3. Repeat this for several random weekdays, spread over all months, until you have at least 10,000 abstracts.
4. Join the files of one year, for example with `cat day*.txt > abstracts_2026.txt`. Do the same for the year before.

Then run:

```
python3 build_word_list.py abstracts_2025.txt abstracts_2026.txt --leave-out old_list.txt --out new_list.txt
python3 check_word_list.py new_list.txt
```

The program keeps words whose share of abstracts has grown at least 1.5-fold and by at least 0.05 percentage points, and
that occur in at least 30 abstracts of the newest year. It leaves out words that refer to AI itself and the words of the
lists after `--leave-out`. The 200 words that have grown most form the list. Plain text files with one abstract per line
work as well, so you can also use abstracts from other sources and fields.

**The sample matters.** We built the list of 2025 in several ways and measured its gap in papers of 2026:

| Abstracts | Gap in SD |
|---|---|
| about 20,000 per year, from all months | 0.81, and 0.77 with completely different abstracts |
| 10,000 per year, from all months | 0.61 |
| 5,000 per year, from all months | 0.47 |
| 2,000 per year, from all months | 0.36 |
| only January to mid-April | 0.24 |
| only mid-September to December | 0.64 |

## 3. The yearly routine

1. **Build** a list from the newest abstracts.
2. **Fix and print** it before you look at any result, together with the years from which it was built.
3. **Check** it for the period that you want to study.
4. **Count**: compare groups of at least 50 papers, or follow a whole collection over time.
5. **Renew** it every year, and report the results of the old and the new list side by side.

## What a list cannot tell you

- **Whether one paper was written with AI.** Even the best list we tested found only about one in four disclosing papers,
  and it also flagged one in ten papers without a disclosure. Never use a list as evidence against an author.
- **How many papers used AI.** The gap compares two groups. It is not a count.
- **Anything about other fields or later years.** The data cover English abstracts of openly available biomedical papers
  that were published up to 2026.

## Files

- `lists/`: the 13 lists of the paper. Two were checked by hand, three were built by the rule above (2024, 2025 and
  January to May 2026), and eight were copied from published papers. The first line of each file names the source.
- `benchmark/`: how often each word occurs in each of the 44,079 abstracts. There are no texts and no author names. Words
  that occur in fewer than three abstracts are left out unless they are on one of the lists.

`experiment/build_benchmark.py` makes these files. It also tests that the checking program gives exactly the numbers of the
paper, and that the building program returns exactly the lists of 2025 and of January to May 2026.
