# ADR 0007: Similarity score, reviewer adjustments and PDF report

- **Status:** accepted
- **Date:** 2026-12-07
- **Code:**
  - `backend/app/detection/scoring.py`
  - `backend/app/reports/`
  - `backend/app/api/analyses.py`: the report, match and exclude-source endpoints, and
    `report.pdf`

## Context

Phase 5 turns stored matches into the number a lecturer reads. The reviewer can then adjust it
by excluding a match or a whole source, and export it. CLAUDE.md fixes the formula:
**similarity % = matched words / words in non-excluded body text**. It leaves four questions
open:

- how overlaps are counted;
- how the breakdowns relate to the total;
- when the score is computed;
- what the PDF contains.

## Decisions

1. **Counted words** are the words of non-excluded chunks. The ingestion step already marks
   chunks as excluded for:
   - the title page, table of contents, references and appendices;
   - quoted passages that carry a citation.

   A word counts when it starts inside a counted span.
2. **Overlaps are counted once in the total.** When two matches or two sources cover the same
   words, those words count once.
3. **By source, each source counts its own words.** Two sources that cover the same passage can
   therefore add up to more than the total. Turnitin and similar tools also show source shares
   this way, and lecturers already read it like that.
4. **By type, each word goes to one type only.** The order of preference is exact, then
   translation, then paraphrase. The type breakdown therefore adds up exactly to the total.
5. **Matches that count** have the verdict `plagiarism` or `unverified`, and are not
   `excluded_by_user`.
   - Matches the AI judged `properly_cited`, `common_academic_phrase` or `false_match` stay
     listed in `/matches`, so a reviewer can check those decisions, but they do not count.
   - An unverified match counts: when the AI is unavailable, nothing is hidden from the reviewer.
6. **The score is computed on every read, never stored.** Excluding a match
   (`PATCH .../matches/{id}`) or a source (`POST .../exclude-source`, reversible with
   `excluded: false`) takes effect at once. The stored matches stay the single source of truth.
7. **PDF** (WeasyPrint, A4, readable in greyscale). It contains:
   - the summary and the sources, with DOI or URL links;
   - the matched passages side by side, numbered by source;
   - each AI explanation, labelled as such;
   - the reviewer's exclusions;
   - what was checked and what was skipped;
   - the models and thresholds used;
   - the disclaimer, in the header and on every page footer.

   It lists the matched passages, not the whole document, which keeps the PDF short for a thesis
   of several hundred pages.

## Consequences

- Report requests rerun the scoring each time. They read the document text, the chunk spans and
  the matches, which takes milliseconds for a thesis. If that ever becomes slow, cache the
  result keyed by the analysis and its latest exclusion change.
- **Open:**
  - The PDF is in English only. A Kiswahili PDF needs translated labels, which could follow the
    UI language.
  - Exclusions record no reason or reviewer. Add both if institutions need an audit trail.
