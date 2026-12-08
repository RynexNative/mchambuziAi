# Mchambuzi AI: frontend design brief

Status: 2026-12-07. Backend Phases 0–3 are done and Phase 4 (external sources + LLM) is built and in testing.
The frontend is only a skeleton (React + Vite + TypeScript + Tailwind + shadcn/ui), so every screen below
still needs to be designed.

This brief describes what the system does today, what it will do next, and every screen, input, state and
message the design has to cover. Colours, typography and brand are **not** specified. They are the
designer's choice.

Legend used throughout:

- **[NOW]**: the backend already supports it, so the screen can be built against the real API.
- **[PHASE 5]**: planned next (report, highlights, exclusions, PDF export). The API shape is fixed in
  `CLAUDE.md` §9–10, but the endpoint does not exist yet.
- **[GAP]**: the design needs it but there is no endpoint yet. Each one is listed again in §12 so the
  backend can add it.
- **[LATER]**: out of scope for the MVP. Do not design it now, but leave room for it.

---

## 1. Product in one paragraph

Mchambuzi AI helps lecturers, supervisors and examiners in Tanzania check theses, dissertations and research
papers for plagiarism. A user uploads a PDF or DOCX and starts an analysis. The system compares the
document with three kinds of source:

- the institution's own repository of past theses;
- open academic sources (OpenAlex, Crossref and CORE);
- (later) the web.

It finds four kinds of match:

- exact copies;
- paraphrases;
- translations between English and Kiswahili;
- for paraphrase and translation matches, a check by an AI model that explains each one.

The user gets a report and decides what is and is not plagiarism. **The tool assists; it never judges.**

What makes it different, and what the design should make visible:

1. Kiswahili works as well as English.
2. Cross-lingual matches (English source translated into Kiswahili, or the reverse) are a headline
   feature.
3. Past local theses that are not online are part of the comparison.
4. Paraphrase is detected by meaning, not just by copied words.

## 2. Non-negotiable product rules (design must respect)

| Rule | What it means for the design |
|---|---|
| The tool assists, a human decides | Every report screen and the PDF show the disclaimer: **"This report assists; final judgement belongs to a human reviewer."** It must be visible without scrolling to the bottom. |
| No accusing language | Never write "guilty", "cheated", "caught", "offender" or "fraud". Use neutral words: "match", "similar passage", "flagged for review", "similarity". |
| Similarity % is not a verdict | Never colour-code the percentage as pass/fail. Do not show a red "FAIL" or a green "PASS". Context helps instead: what was compared and what was excluded. |
| AI output is a hint | LLM explanations and confidence are labelled as AI-generated and as needing human review. |
| Honest coverage | State plainly that paywalled journal full text is **not** covered. Show which sources were actually searched for each analysis, and which ones failed or were skipped. |
| Correct citation is not plagiarism | Quoted and cited passages, the references/bibliography, the title page and the table of contents are excluded from the score. The user should be able to see what was excluded. |
| Privacy | A lecturer's upload is **never** added to the comparison repository automatically. Only an admin can add it, with an explicit action. |
| No AI-written-text detection | Do not design an "AI-generated text" score. It is out of scope. |

## 3. Users and roles

| Role | Can do | Cannot do |
|---|---|---|
| **Lecturer / Supervisor** | Log in, upload documents, view own documents, start analyses, read matches and reports, exclude matches or sources (Phase 5), export PDF (Phase 5) | See other people's documents, manage the repository, create users |
| **Admin (institution)** | Everything a lecturer can do, plus: see all documents of their institution, manage the comparison repository (upload straight into it, add an existing document, remove), create users | See other institutions' documents |
| Student | [LATER] pre-check own work | Out of scope for the MVP |

Visibility rule (backend-enforced): a lecturer sees only their own uploads. An admin sees their own uploads
and every document of their institution. If an admin has no institution (single-institution install),
they see everything.

Navigation differs by role. The admin sees an extra **Repository** section and a **Users** section.

## 4. Language and accessibility

- **Bilingual UI: English and Kiswahili**, with a language switch that is always reachable (header).
  Remember the choice per user/browser. All UI strings come from a translation file, never hard-coded.
- Document content can be English, Kiswahili or mixed. Show a small language tag (`EN` / `SW` / `Mixed`)
  for each document and each match side, because a cross-lingual match pairs a Kiswahili passage with an
  English one.
- AI explanations come in English by default. The server setting `EXPLANATION_LANGUAGE` can switch them
  to Kiswahili. The UI language does **not** change them.
- Accessibility: WCAG 2.1 AA. Do not convey meaning by colour alone (match types need a label or pattern
  as well as a colour). Everything works by keyboard, with visible focus and screen-reader labels for
  highlights.
- Responsive: desktop-first (report reading is a desktop task), but all screens must work on a tablet and
  remain usable on a phone (upload, status, summary).
- Low-bandwidth friendly: users may be on slow connections. Avoid heavy assets and show progress for
  uploads.

## 5. Site map

```
Public
└── Login

Signed in (all roles)
├── Documents (home)                 list of my documents
│   ├── Upload document              (dialog or page)
│   └── Document detail              metadata, extraction result, analyses
│       ├── Extracted text / sections / chunks viewer
│       └── Analysis
│           ├── Progress (queued / running)
│           ├── Matches list           [NOW]
│           └── Report viewer          [PHASE 5] summary + highlighted document + match panel
│               └── Export PDF         [PHASE 5]
├── Account menu                     current user, language switch, log out
└── About / coverage                 what is and is not compared (static page)

Admin only
├── Repository                       comparison corpus
│   ├── Upload to repository
│   └── Add existing document / remove
└── Users
    └── Create user
```

## 6. Screens, inputs and states

For each input: field, type, required, rules, and the exact server error the UI must handle. Server errors
come back as JSON `{"detail": "<message>"}` (or a validation list for 422). The UI should show friendly
translated text and may show the raw message as secondary detail.

### 6.1 Login [NOW]

`POST /auth/login`, body JSON.

| Field | Type | Required | Rules |
|---|---|---|---|
| Email | email | yes | Max 320 chars. Trimmed and lower-cased by the server. Must contain `@` and a domain with a dot, and no spaces |
| Password | password | yes | Max 1024 chars. Show/hide toggle |

- Button: **Log in**. Disable it while submitting.
- Success: the response is `{access_token, token_type: "bearer"}`. Store the token, go to Documents.
- Errors:
  - 401 `"Wrong email or password"`: show one generic message and never say which one was wrong.
  - 422: invalid email format.
  - Network error: "Cannot reach the server."
- The session lasts **8 hours** (`JWT_EXPIRE_MINUTES=480`). On any 401 later (`"Not authenticated"`), send
  the user to Login with a message "Your session has ended, please log in again", and return them to where
  they were after login.
- There is no self-registration, no "forgot password" and no "remember me" in the MVP. Add the line "Accounts
  are created by your institution's admin."

### 6.2 App shell (all signed-in screens)

- Header: product name, main navigation (Documents; Repository and Users for admins), language switch
  EN/SW, account menu (email, role, **Log out**). Log out only clears the token; there is no server call.
- A persistent but quiet footer or link: "About coverage" (see §6.12).
- `GET /auth/me` gives the name, email, role and institution for the account menu.

### 6.3 Documents list (home) [NOW]

`GET /documents?offset=&limit=` (limit 1–200, default 50). Newest first.

Columns or cards per document:

| Field | Source | Notes |
|---|---|---|
| Title | `title` | Defaults to the file name if none was given |
| File | `filename`, `mime_type` | Show PDF / DOCX icon |
| Uploaded | `created_at` | Relative ("2 hours ago") + full date on hover |
| Language | `language` | `en` / `sw` / `mixed` / empty until extracted |
| Pages | `page_count`, `ocr_page_count` | PDF only (DOCX has no pages → show "—"). If `ocr_page_count > 0`: "12 pages (3 scanned, read by OCR)" |
| Status | `status` | `uploaded` → "Processing…", `extracted` → "Ready", `failed` → "Could not read file" |
| In repository | `in_repository` | Badge, mostly relevant for admins |
| Latest analysis | [GAP] | Similarity % / status of the latest analysis. No endpoint yet (see §12) |

- Primary action: **Upload document**.
- Row action: open the document; if status is `extracted`, offer **Start analysis**.
- Pagination: the API returns a plain list with **no total count**. Use "Load more" or Next/Previous, and
  treat a page shorter than `limit` as the last page.
- [GAP] Search, filter and sort are not supported by the API yet. Design them as an optional later addition.
- Empty state: "No documents yet. Upload a thesis, dissertation or paper (PDF or DOCX) to check it."
- Status polling: while any document is `uploaded`, poll every few seconds until it is `extracted` or
  `failed`.

### 6.4 Upload document [NOW]

`POST /documents`, `multipart/form-data`.

| Field | Type | Required | Rules |
|---|---|---|---|
| File | file picker + drag-and-drop | yes | **PDF or DOCX only** (detected by content, not just extension). Max **50 MB** (`MAX_UPLOAD_MB`, configurable). PDFs up to **600 pages** (`MAX_PAGES`, configurable). Must not be empty or password-protected. Old `.doc` is not accepted |
| Title | text | no | Max **500** characters. If empty, the file name is used. Suggest prefilling from the file name |

Show near the drop zone (privacy note): "Your document is only compared, not stored in the comparison
repository. Only an admin can add a document to the repository."

Upload states:

1. Idle (drop zone).
2. File chosen: show name and size. Check type and size on the client before sending.
3. Uploading: progress bar with % (large files on slow links).
4. Uploaded: the server answers immediately with the Document in status `uploaded`. Text extraction then
   runs in the background (seconds to minutes; scanned PDFs need OCR and take longer). Go to Document
   detail, which shows "Reading the document…".

Errors at upload time:

| HTTP | Message | UI copy idea |
|---|---|---|
| 413 | `The file is larger than 50 MB.` | Show the limit |
| 415 | `Only PDF and DOCX files are accepted.` | Mention that `.doc` should be saved as `.docx` |
| 422 | `The file is empty.` | |
| 422 | title too long | Inline under Title |

Errors after upload (the document ends `failed`; `error` holds a safe message to show as is):

- `The PDF file is damaged or not a PDF.`
- `The PDF is password-protected.`
- `The PDF has N pages; the limit is 600.`
- `The DOCX file is damaged or not a Word document.`
- `The file is not a Word document.`
- `The DOCX file is too large once unpacked.`
- `No text could be extracted from the file.`

For a failed document, offer **Upload again**. There is no retry endpoint, and no delete yet ([GAP]).

### 6.5 Document detail [NOW]

`GET /documents/{id}`

- Header: title, file name, type, uploaded date, language, pages / OCR pages, status, repository badge.
- Status `uploaded`: "Reading the document…", with an indeterminate progress indicator (no % is available
  for extraction). Poll `GET /documents/{id}`.
- Status `failed`: show `error` in a clear but calm panel, plus **Upload again**.
- Status `extracted`:
  - **Start analysis** button (`POST /documents/{id}/analyses`, no body). A 409 `Text is not available
    (status: …)` means it is not extracted yet.
  - Analyses list for this document: `GET /documents/{id}/analyses`, newest first (date, status). A
    document can be analysed several times (for example after the repository grows).
  - Tabs or links: **Text**, **Sections**, **Chunks** (mainly useful for checking extraction; could be an
    "Advanced" area).
- Admin only: **Add to comparison repository** (see §6.10) with a confirmation dialog.

#### 6.5.1 Extracted text / sections / chunks viewer [NOW]

- `GET /documents/{id}/text` → `{document_id, text}`. Every offset (sections, chunks, matches) indexes
  this string.
- `GET /documents/{id}/sections` → list of `{kind, start_char, end_char, excluded}`. `kind` is one of
  `title_page`, `toc`, `abstract`, `body`, `references`, `appendix` or `other`.
- `GET /documents/{id}/chunks?offset=&limit=` (limit 1–500, default 100) → `{total, offset, limit,
  items}`. Each chunk has `index`, `text`, `start_char`, `end_char`, `language`, `excluded` and
  `exclusion_reason` (for example `references` or `quoted_and_cited`).
- Design: the full text with excluded regions visually muted and labelled ("Excluded: references",
  "Excluded: quoted and cited"). An outline of sections on the side lets the user check that the
  bibliography and quotations were recognised. This builds trust in the score.
- Texts can be long (hundreds of pages), so plan for virtualised scrolling.

### 6.6 Analysis progress [NOW]

`GET /analyses/{id}`, polled every ~2–3 s while it is not finished.

| Field | Meaning |
|---|---|
| `status` | `queued` → `running` → `completed` or `failed` |
| `progress` | 0–100 |
| `stage` | current step (below); `null` when queued or finished |
| `error` | safe message if failed |
| `created_at`, `completed_at` | timestamps |
| `config_snapshot` | models, versions, thresholds and what happened (see §6.9) |

Stages in order, with suggested user-facing labels (EN / SW drafts, to be reviewed):

| `stage` | Progress range | EN label | SW label (draft) |
|---|---|---|---|
| (queued) | 0 | Waiting in queue | Inasubiri kwenye foleni |
| `exact` | 5–20 | Looking for copied text | Inatafuta maandishi yaliyonakiliwa |
| `semantic` | 20–60 | Looking for paraphrases and translations | Inatafuta maana zinazofanana na tafsiri |
| `external` | 60–80 | Searching open academic sources | Inatafuta kwenye vyanzo vya kitaaluma vilivyo wazi |
| `merging` | 80 | Combining results | Inaunganisha matokeo |
| `verification` | 82–99 | AI is reviewing the matches | AI inakagua mfanano |
| completed | 100 | Done | Imekamilika |

- Expected duration: a few minutes; longer with many external sources or a slow local AI model. Hard
  limit: 1 hour (`ANALYSIS_TIMEOUT_SECONDS`). Tell the user they can leave the page and come back.
- Stepper or progress bar with the stage list. Avoid a fake ETA.
- Failed: show `error`. The generic text is `The analysis failed. Try again, or contact an admin.`, and a
  queueing failure is `The analysis could not be queued. Try again later.` Offer **Try again** (start a
  new analysis).
- Important: when external sources or the AI model are **unavailable**, the analysis still **completes**.
  This is not a failure. It is shown in the result (§6.9).

### 6.7 Matches list [NOW: available today, before the Phase 5 report]

`GET /analyses/{id}/matches?offset=&limit=` (limit 1–500, default 100) → `{total, offset, limit, items}`
in document order. A 409 `Results are not available (status: …)` means the analysis is not completed (same for the report and PDF).

Each match:

| Field | Show as |
|---|---|
| `start_char`, `end_char` | location in the submitted text (used for highlighting and for "jump to") |
| submitted passage | `text.slice(start_char, end_char)` from the document text |
| `source_text` | the matching source passage |
| `source_type` | `repository` (local thesis), `openalex`, `crossref`, `core`, `semantic_scholar`, `web` |
| `source_ref` | repository document id, DOI or URL. DOI → link `https://doi.org/<doi>`; URL → link; repository → title only, no external link |
| `source_title` | source title (may be empty) |
| `match_type` | `exact` (copied), `paraphrase` (same meaning, reworded), `translation` (EN↔SW) |
| `similarity` | 0–1 → show as %. For exact matches: share of the chunk's words in copied runs. For paraphrase/translation: meaning similarity. Label them differently, since they are not the same kind of number |
| `verdict` | see table below |
| `confidence` | 0–1 or empty (AI confidence) |
| `explanation` | short AI explanation or empty |
| `excluded_by_user` | [PHASE 5] user has excluded it |

Verdict labels (no accusing words):

| `verdict` | Label | Notes |
|---|---|---|
| `plagiarism` | "Likely unattributed match" / "Needs review" | Never the word "plagiarism" as a judgement in big type. If the word is used at all, call it the AI's assessment |
| `unverified` | "Not reviewed by AI" | Normal for **all exact copies** (they are never sent to the AI) and whenever the AI was unavailable |
| `common_academic_phrase` | "Common academic phrase" | Hidden from the report score |
| `properly_cited` | "Properly cited" | Hidden from the report score |
| `false_match` | "Not a real match" | Hidden from the report score |

Design the match card or panel as a **side-by-side comparison**: submitted passage on one side, source
passage on the other, each with a language tag. For translations, make the cross-language pairing obvious
(for example "Kiswahili ↔ English").

Empty state (completed, 0 matches): "No similar passages were found in the sources that were checked." Also
show which sources those were (§6.9). Do not say "original" or "clean".

### 6.8 Report viewer [PHASE 5]

`GET /analyses/{id}/report` → Report:

| Field | Show as |
|---|---|
| `similarity_percent` | the headline number: "Similarity 23%" |
| `total_words` | words counted (body text, excluding references, quotations and so on) |
| `matched_words` | words in verified or unverified matches |
| `by_source[]` | `{source_type, source_ref, source_title, matched_words, percent}`: ranked source list |
| `by_type` | `{exact, paraphrase, translation}` → % each |
| `matches[]` | only verdict `plagiarism` or `unverified`, not excluded by the user |
| `disclaimer` | always shown |

Score formula (explain it in a tooltip or "How is this calculated?"): **similarity % = matched words ÷
words in the non-excluded body text**.

Layout to design (three areas):

1. **Summary**: similarity %, words counted, breakdown by match type, top sources, disclaimer, and what
   was searched (coverage panel §6.9).
2. **Document view**: the full extracted text with matched passages highlighted. Different match types
   are distinguishable without colour alone, and each source gets a number (like footnote markers [1],
   [2]…). Excluded regions are muted. Clicking a highlight opens that match. Plan for overlapping matches
   from different sources.
3. **Match / source panel**: the list of sources with % and matched words. Selecting a source highlights
   only its passages. Each match shows the side-by-side comparison, type, similarity, verdict, AI
   explanation (labelled "AI explanation; review it yourself") and the source link.

User actions (Phase 5):

| Action | API | Input | Effect |
|---|---|---|---|
| Exclude / include one match | `PATCH /analyses/{id}/matches/{match_id}` | toggle `excluded_by_user: true/false` | The match leaves or re-enters the score; the score is recomputed |
| Exclude a whole source | `POST /analyses/{id}/exclude-source` | the source (`source_type` + `source_ref`) | Every match from that source is excluded; the score is recomputed. Must be reversible (include again) |
| Export PDF | `GET /analyses/{id}/report.pdf` | none | Downloads the report as it currently stands, including exclusions and the disclaimer |

- Excluding needs no reason field in the MVP. Consider an optional note for later ([LATER]).
- Show clearly when the score has been adjusted by the user: "Adjusted: 3 matches and 1 source excluded by
  the reviewer". Allow "Reset exclusions".
- Matches with verdict `common_academic_phrase`, `properly_cited` or `false_match` are not in the report.
  Consider a "Show items the AI set aside" toggle so the reviewer can check the AI's decisions.

#### 6.8.1 PDF report [PHASE 5]

Print layout (designed separately from the screen):

- Header: document title, file name, date analysed, analysed by.
- Summary: similarity %, words counted, by type, by source.
- Highlighted passages with source numbers.
- Source list with links.
- Exclusions made by the reviewer.
- Coverage (what was searched).
- Model and threshold summary (reproducibility).
- The disclaimer on **every page** (footer).

Layout: A4, printable in greyscale (use patterns or labels, not only colour).

### 6.9 "What was checked" / coverage panel [NOW: data exists in `config_snapshot`]

Shown on every completed analysis and in the PDF. It is built from `config_snapshot`:

| Item | Where | Display |
|---|---|---|
| Local repository | `repository_documents` | "Compared with 128 theses in your institution's repository" |
| Exact / semantic thresholds | `exact`, `semantic` | Advanced/collapsible: shingle size, minimum words, similarity threshold, embedding model + revision |
| External sources | `external_result.status` (`completed`, `disabled`, `no_queries`) and `external_result.sources.{openalex,crossref,core}` → `searched`, `from_cache`, `records`, `error` | "Open sources: OpenAlex ✓ (12 works), Crossref ✓ (8), CORE ✗ unavailable". Show a source that failed as **skipped, not as an error of the analysis** |
| How queries were made | `external_result.queries_from` (`llm` / `title` / `none`) | e.g. "Searched using the document title (AI query writing was unavailable)" |
| AI review | `verification` (provider, model) and `verification_result.status` (e.g. `unavailable`) | "AI review: done with <model>" or "AI review was unavailable; matches are marked Not reviewed" |
| Always | static | "Paywalled journal full text is not covered." |

Use the field names exactly as the backend returns them. If a key is missing (older analyses from before
Phase 4), hide that line.

### 6.10 Repository (admin) [NOW]

Explain the purpose at the top: "Documents in the repository are used as comparison sources for every
analysis in your institution. Add only approved past theses or documents you have permission to use."

- List: `GET /repository/documents?offset=&limit=` (limit 1–200, default 50), with the same fields as the
  documents list. No total count, so paginate as in §6.3.
- **Upload to repository**: `POST /repository/documents`, multipart. Fields, limits and errors are the
  same as §6.4 (File required; Title optional, max 500). The document is added to the repository
  directly. After upload it shows extraction status, then becomes searchable. Searching by meaning needs
  an extra background step, which usually takes a few minutes ([GAP]: no "indexing" status field yet;
  see §12).
- **Add an existing document**: `POST /repository/documents/{id}` (from Document detail or from a picker
  of the institution's documents). A confirmation dialog is required: "This document will be used as a
  comparison source for everyone in your institution." 409 `Text extraction failed for this document;
  upload it again.`
- **Remove from repository**: `DELETE /repository/documents/{id}` → 204. Confirmation dialog; the
  document itself is kept, only its comparison data is removed. 404 `Document is not in the repository`.
- Empty state: "The repository is empty. Add past theses so new submissions can be compared with them."
- Scope note: in the default setup (`REPOSITORY_SCOPE=institution`), only the admin's institution's
  repository is used.

### 6.11 Users (admin) [NOW for create; GAP for list]

Create user: `POST /auth/register`, JSON.

| Field | Type | Required | Rules |
|---|---|---|---|
| Email | email | yes | As in Login (max 320, valid format) |
| Password | password | yes | **At least 10 characters**, max 1024. Offer "Generate password" and show it once so the admin can pass it on |
| Role | select | no (default `lecturer`) | `lecturer` or `admin` |
| Institution | (hidden) | no | Automatically the admin's own institution. An admin cannot add users to another institution (403 `Admins can only add users to their institution`) |

- Success: 201 with `{id, email, role, institution_id}`.
- Errors:
  - 409 `A user with this email already exists`.
  - 422 password too short or invalid email.
  - 403 `Admins only` if a lecturer reaches the screen.
- List, deactivate / reactivate, reset password and change role: `GET /users`, `PATCH /users/{id}`,
  `POST /users/{id}/password` (ADR 0008). Platform admins pick the institution when creating a user.

### 6.12 About / coverage page (static)

- What is compared: the institution's repository of past theses, OpenAlex, Crossref and CORE (open-access
  abstracts and, with a key, full text).
- What is **not** compared: paywalled journal full text, most of the web (web search is not enabled yet),
  and other institutions' repositories (needs data-sharing agreements).
- How matching works: exact copy; paraphrase by meaning; translation between English and Kiswahili; AI
  review of paraphrase and translation matches.
- What is excluded from the score: references/bibliography, properly quoted and cited passages, title
  page, table of contents.
- Privacy:
  - Uploads are not added to the repository unless an admin does it.
  - Only the specific suspect passage and its source passage are sent to an AI model, never the whole
    document.
  - The AI can be a local model, so nothing leaves the server.
- The disclaimer.

### 6.13 Global states and system messages

Design these once and reuse them:

- Loading skeletons for lists and the document view.
- Empty states (documents, repository, matches, users).
- Error banner: network down / server error (500) / 503 from `/health/ready` (the system is starting or
  the database is unavailable).
- Toasts for success:
  - "Document uploaded"
  - "Analysis started"
  - "Added to repository"
  - "Removed from repository"
  - "User created"
  - "Match excluded" (Phase 5)
- Confirmation dialogs: add to repository, remove from repository, exclude a source (Phase 5).
- Permission screen: 403 `Admins only`.
- Not found: 404 `Document not found` / `Analysis not found`. The same message appears for items that
  exist but belong to someone else, by design.
- Session expired (401).

## 7. Data dictionary (enums the UI must label in both languages)

| Enum | Values |
|---|---|
| Document status | `uploaded`, `extracted`, `failed` |
| Language | `en`, `sw`, `mixed` |
| MIME type | `application/pdf`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| Section kind | `title_page`, `toc`, `abstract`, `body`, `references`, `appendix`, `other` |
| Analysis status | `queued`, `running`, `completed`, `failed` |
| Analysis stage | `exact`, `semantic`, `external`, `merging`, `verification` |
| Source type | `repository`, `openalex`, `crossref`, `core`, `semantic_scholar`, `web` |
| Match type | `exact`, `paraphrase`, `translation` |
| Verdict | `plagiarism`, `common_academic_phrase`, `properly_cited`, `false_match`, `unverified` |
| User role | `lecturer`, `admin` |

The TypeScript mirror of all contracts is `frontend/src/types/contracts.ts`. A backend test fails if it
drifts from the Python side.

## 8. Key user flows

1. **Lecturer checks a thesis.** Log in → Upload (file + optional title) → wait for "Ready" → Start
   analysis → watch the stages → open results → read the summary and coverage → go through highlighted
   passages side by side → (Phase 5) exclude correctly attributed matches or a source → export PDF → make
   their own judgement.
2. **Scanned thesis.** The same flow, but extraction takes longer (OCR). The document shows "N pages read
   by OCR", so the user knows the text may contain recognition errors.
3. **Admin builds the repository.** Repository → Upload to repository (one or many past theses) → wait for
   extraction and indexing → the documents appear in the list.
4. **Admin adds an approved submission.** Document detail → Add to comparison repository → confirm.
5. **Admin creates a lecturer account.** Users → Create user → email, generated password, role → share the
   credentials outside the system.
6. **Degraded run.** External sources or the AI model are unavailable → the analysis still completes → the
   coverage panel explains what was skipped → matches show "Not reviewed by AI".

## 9. Content and tone guide

- Calm, factual, neutral. The reader is an academic making a serious decision about a student.
- Prefer "similar passage", "match" and "source". Avoid "violation", "offence", "stolen" and "copied by
  student".
- Numbers carry context: "23% of 8,412 counted words".
- Explain any excluded content wherever a number is shown.
- AI text is always marked as AI. The human is always the decision-maker.
- Kiswahili copy should be written or reviewed by a fluent speaker, not machine-translated.

## 10. Technical constraints for the designer

- Stack: React + Vite + TypeScript + Tailwind CSS + **shadcn/ui** components. Designing with shadcn
  primitives (Dialog, Table, Tabs, Badge, Toast, Progress, Tooltip, Sheet, Dropdown) keeps the build
  cheap.
- Colours, type scale, spacing and icon set: designer's choice. Please deliver tokens (colour roles: at
  least 3 distinct match-type colours + 1 muted "excluded" style + focus colour; light theme required,
  dark theme optional).
- Highlights need to work over long text (hundreds of pages) and with overlapping matches.
- The API base URL comes from `VITE_API_URL`. Auth is a Bearer token in the `Authorization` header.
- The app is served by Nginx as a single-page app, so deep links (`/documents/{id}`, `/analyses/{id}`)
  must work.

## 11. Roadmap visible to the design

| Phase | State | What the UI gets |
|---|---|---|
| 0–1 Setup, ingestion | Done | Upload, extraction, OCR, sections, chunks |
| 2 Exact match | Done | Exact matches against the local repository; repository admin |
| 3 Semantic + cross-lingual | Done | Paraphrase and EN↔SW translation matches |
| 4 External sources + AI | Done | OpenAlex / Crossref / CORE matches with links; AI verdicts and explanations; coverage information |
| **5 Report** | Built (backend and app screens) | Score, report viewer with highlights, exclude match/source, PDF export; institutions, people, activity log and usage statistics (ADR 0008) |
| 6 Evaluation + demo | After | Metrics, tuning, demo script (no new screens) |
| Later | Not scheduled | Student pre-check, web search source, AI-text indicator (weak signal only), other institutions' repositories, MinIO storage |

## 12. Backend gaps the design exposes

Closed since this brief was written (2026-12-07):

- `GET /auth/me`, `POST /auth/password`.
- `GET /documents/{id}/analyses` and `GET /documents?uploaded_by=`.
- User management (list, create, deactivate, reset password, change role), the activity log, usage
  statistics and institutions for platform admins (ADR 0008).
- Phase 5 endpoints: report, match exclusion, source exclusion, PDF export (ADR 0007).

Still open. The design can include them, but each needs an endpoint first:

1. A "latest analysis" (status and similarity %) per row of the documents list.
2. Total counts for `GET /documents` and `GET /repository/documents` (they return plain lists today).
3. Search and sort on documents.
4. Delete a document (lecturer's own; admin).
5. Retry ingestion for a failed document.
6. Repository indexing status: has the "by meaning" embedding finished?
