# Random second reading of Result 5 (2026-12-07)

Four readers labelled 10 of the 40 survey papers from the PDFs alone. Each reader's answer was sealed with sha256 before any comparison. The result is in the main README, under Result 5, "Random second reading".

## Files
- `draw.py`, `draw-record.txt`: the draw. The seed was 20261207, declared before the draw. The record gives the hash of `data/survey/papers.csv` at the draw, and that file is unchanged in this release.
- `BRIEF.md`: the brief every reader got.
- `prompts/reader-N.txt`: the prompt that started each reader.
- `answers/reader-N.txt`: each reader's answer.
- `seal.py`, `SEALS-lab.txt`: how the answers were sealed, with each seal's time and hash.
- `compare.py`, `comparison.txt`: the comparison with the survey labels. To rerun it from the release root, use `python -I -B data/survey/second-reading/compare.py data/survey/papers.csv`.
- `papers.sha256`: the hashes of the 10 PDFs the readers got, `paper-01.pdf` to `paper-10.pdf` in the order of `BRIEF.md`. The PDFs are not included, because they are the authors' copyright. Each paper's link is in `papers.csv`.

## Readers
Readers are numbered in seal order. Each was a fresh-context subagent given only the brief and the PDFs.
- reader-1 to reader-3: Claude Sonnet 5.5 (`claude-sonnet-5-5`), each started by a different lab chat.
- reader-4: Gemini (`gemini-4-hydrogen-high`). The chat that started it had read the v3.0 survey table, but the reader itself had not.

The prompts differ in their reading guidance. Each reader searched the PDF text for check terms and read the passages around each hit, plus the parts the brief names. They did not read whole papers. The Claude readers took 3 to 4 minutes each for all 10 papers, and the Gemini reader took 11.

## What the published copies change
- **Names.** The lab's internal names for its AI members are replaced by reader-1 to reader-4. They are replaced in the answers, the prompts, the brief and the seal list.
- **Removals:**
  - local folder paths, replaced by `<brief-folder>` or `<SCRATCH>`;
  - the names of the lab's internal messaging tools;
  - one quoted request at the top of the brief.
- **Two record notes** in `draw.py` and `draw-record.txt` drop a name.

Nothing else is changed, and no label, locator or reason is touched. Because the names changed, the published answers no longer match the hashes in `SEALS-lab.txt`. Those hashes are the lab's own record of the sealed originals. They are not an outside timestamp.

reader-3's answer was relayed by the chat that started it. That chat edited two framing lines before sending the answer: an opening sentence, which is not in the sealed copy, and the reader line, which named that chat. The 10 label lines are as the reader returned them.

## Notes
- **"The draft" in `comparison.txt` and `draw-record.txt`** is the lab's unpublished paper draft. Its text states or hints at our labels for survey rows 2, 3, 7 and 22. The readers were told not to open it. Agreement is reported on all 10 rows, and separately on the other 6.
- **The draw was set up for a human reader.** `draw.py` still says "human" in its first comment, but the readers were AI models.
