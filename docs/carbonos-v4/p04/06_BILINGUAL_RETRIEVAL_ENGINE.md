# 06. Bilingual retrieval

## Two ways to search

| | R1, default | R2, optional |
|---|---|---|
| Method | Words (BM25+), with a Bangla–English glossary | R1 plus vectors (multilingual-e5-small), fusion and reranking |
| Needs PyTorch | No | Yes |
| Switch | `ESG_COPILOT_RETRIEVAL_TIER=sparse` | `=r2`. If the model is missing, R1 serves and the page says so |

## Result

55 answerable questions of the first frozen set, run once on `f56ec34` ([file](evidence/confirmatory-retrieval.json)):

| | R1 | R2 |
|---|---|---|
| nDCG@5 | 0.865 | 0.916 |
| MRR | 0.837 | 0.915 |
| Relevant pages among the first five | 98.8 % | 97.9 % |
| Median time of a search | 0.5 ms | 27 ms |

R2 ranks better by 0.051 (95 % interval 0.010 to 0.095, paired bootstrap). **R1 stays the default.** Both find a right page among the first five for every question, the answer quotes from all five, and R2 needs PyTorch and the model in the web service. A better score alone is no reason to change it, as the brief says. If the collection grows from two documents to many, measure again.

Older figures of phase 04B are kept in its documents. They come from other questions and are not comparable.

## How Bangla and English meet

- Words are normalised, digits are converted, and Bangla endings are removed.
- A glossary links 266 Bangla terms to English ones, for example "ডিজেল" to "diesel" and "gas/diesel oil".
- A Bangla name directly before its Latin form in brackets counts as explained by it.
- Bangla words that are neither everyday words nor in the glossary nor in any source are treated as unknown. They can lead to a refusal, never to a guess.

## Documents

- PDFs are cut at headings and tables, not at a fixed length. Table rows stay together.
- The last lines of a page are no longer indexed twice (`0730868`).
- Every passage carries source, edition, date, page, hash, namespace and, for an organization's own documents, facility and evidence record.
- Only documents that a second person approved are indexed. A new version removes the old one from the index.
- Documents whose text layer has lost letters are not quoted. Two Bangla bills of the demonstration show 0 passages for that reason.
- At most 5,000 passages of an organization are compared for a question. If there are more, the answer says so.

## Tables

Numbers from the IPCC tables do not come from passages. They come from cells with row, column, unit and page (`table_cells.py`). Since P04 these cells are stored in `corpus/official/tables.json`. A test reads the PDFs again and compares every cell. This cut the slowest first answer from 7.4 s to 0.03 s.

## Not built, and why

| Idea | Reason |
|---|---|
| Splitting a question into several | No question of the sets needed it |
| A learned reranker as default | See above |
| A vector database | Two documents and some bills fit in memory |
