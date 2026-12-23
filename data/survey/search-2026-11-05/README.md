# Result 5: the 2026-11-05 keyword search

The first step of the survey's search, run on 2026-11-05 between 13:47:32 and 13:47:57 UTC as two runs, A and B. The files hold the commands exactly as they ran and their printed output. Each block starts with `##### run <A or B> <time, UTC>`, in time order.

- `search-commands-2026-11-05.txt`: the commands.
- `search-results-2026-11-05.txt`: what each command printed.

**What ran.**
- 25 queries to the arXiv API (`search_query` values):
  - Run A, queries 1 to 5, sorted by submission date: superoptimization, equality saturation, rewrite, peephole, resynthesis.
  - Run A, queries 6 to 14, sorted by relevance. Only entries dated 2024 or later were printed. Queries 6 to 12 name Quarl, a parallel optimizer, Wisq, Feynman phase folding, BQSKit, Qiskit's transpiler and tket; queries 13 and 14 pair rewrite rules and ZX with reinforcement learning.
  - Run B, queries 15 to 20, sorted by submission date.
  - Run B, queries 21 to 25, sorted by submission date. Only arXiv ids starting 24, 25 or 26 were printed.
- One OpenAlex query (run A, 13:47:32): `search=quantum circuit optimization equivalence checking`, published from 2024-01-01.
- One connectivity probe (run B, 13:47:38: `all:T-count` with max_results=3, which printed no entries because the plain-http request was not redirected, and a header check of one abstract page). It is not counted as a query.
- Run A's first block also fetched two arXiv abstract pages by id. Those are not searches.

**What came back.**
- 10 of the 25 arXiv queries returned no entries: queries 2, 6, 11 and 12, and all six of queries 15 to 20 (most likely one failed batch).
- The OpenAlex query failed: the API answered "Search temporarily unavailable".
- So 11 of the 26 queries gave nothing, and a rerun today will not give the same lists.

**What the step was.** The search was seeded. Run A was given a list of named methods to look for (among them QUESO, GUOQ, Quarl, Wisq, Feynman phase folding, BQSKit resynthesis, Qiskit's AI transpiler passes and tket), and both runs were given papers already read, to skip. So this step was keyword queries plus a seeded candidate list, not a keyword search alone. The later steps (papers citing GUOQ, 2026-11-06, and a scan of new 2026 papers, 2026-11-25) are described in the main README.

**Two things this explains** (see "The three known misses" in `../post-freeze/README.md`):
- Quarl was searched by name (query 6). The relevance queries printed only entries dated 2024 or later on arXiv, and Quarl's arXiv v1 is dated 2023, so the date rule dropped it.
- The queries for Qiskit's AI transpiler (11) and tket (12) returned no entries. The BQSKit query (10) returned 6 entries from 2024 or later, none of them the resynthesis paper named there.

**How these files were made.** They were extracted from the run records on 2026-12-11 and 2026-12-14. Only the block headers were shortened (run letter and time). The command and output text is unchanged, except that line ends are plain LF.
