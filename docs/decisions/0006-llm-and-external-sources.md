# ADR 0006: LLM verification and external sources

- **Status:** accepted. The choice of local model is provisional until it is measured on a GPU
  machine.
- **Date:** 2026-12-07
- **Evidence:** [`eval/experiments/llm_verification.md`](../../eval/experiments/llm_verification.md)
- **Code:** `backend/app/llm/`, `backend/app/sources/`, `backend/app/detection/external.py`,
  `backend/app/workers/external.py`, `backend/app/workers/verification.py`, migration
  `0005_external_source_cache`

## Context

Phase 4 adds two things:

- **LLM verification.** Each paraphrase or translation candidate gets a verdict and a short
  explanation.
- **External sources.** These are OpenAlex, Crossref and CORE. An LLM writes the search queries.

Constraints from CLAUDE.md and from the team:

- Both providers (Anthropic and Ollama) must be available and chosen by configuration.
- Real tests use Ollama.
- Missing keys or failing services must never stop an analysis.
- Only the two passages being compared may leave the server.

## Decisions

1. **One small LLM interface.** The `LLM` protocol has a single method, `complete_json(system,
   user, schema)`, with two adapters:
   - Anthropic uses `output_config.format` with a JSON schema and effort `low`.
   - Ollama uses `/api/chat` with `format` set to the schema and temperature 0.

   `ask_json` validates the answer with Pydantic and retries once. After that the match stays
   `unverified`. An unreachable provider (`LLMError`) does not fail the analysis: it completes,
   and the snapshot records `verification_result.status = "unavailable"`.
2. **Only paraphrase and translation matches are verified.** Exact copies are never sent to the
   LLM: the copied words are already the evidence. The prompt and user template are versioned
   (`verify_v1`), and each one sends only the suspect passage and the source passage, clipped to
   2000 characters.
3. **Search queries.** The LLM writes one or two English queries for each of 6 passages spread
   over the document (`queries_v1`). Without an LLM, the document title is used if it has at least
   2 words.
4. **External sources are optional and cached.**
   - Every response is cached in `external_cache` (JSONB, 30 days).
   - A source that fails is skipped for the rest of the analysis.
   - Results are interleaved and de-duplicated, with at most 40 works per analysis and at most
     400 sentences per work.
   - Works are compared in memory with the same exact matcher (ADR 0004) and the same embeddings
     (ADR 0005) as the repository.
5. **Configured local model: `gemma3:27b` on a GPU.** This is provisional (see Measurement).
   Candidates to compare on the GPU machine are `qwen3:32b` and `aya-expanse:32b`.
   `docker-compose.gpu.yml` gives the Ollama container the GPU, and the `ollama-pull` service
   downloads `LLM_MODEL`.

## Measurement

`eval/experiments/llm_verification.py` sends 94 cases through the real `verify_v1` prompt.

| Category | Expected outcome | `qwen2.5:3b` (CPU) |
|---|---|---|
| Translations EN→SW / SW→EN | `plagiarism` | 0/12, 0/12 |
| Paraphrases EN / SW | `plagiarism` | 0/12, 0/12 |
| Quoted or cited | `properly_cited` | 1/12 |
| LaBSE hard negatives | not `plagiarism` | 24/24 |
| Generic academic phrases | not `plagiarism` | 10/10 |

Speed: a median of 24 s per case, at about 4 tokens per second on 4 CPU cores.

The 3B model never answers `plagiarism`. Its explanations often say "the core meaning is the
same" and then still choose `common_academic_phrase`, so it cannot apply the verdict
definitions. Its 34/34 on negatives is not a strength: it says "not plagiarism" to everything.

**`qwen2.5:3b` is unusable for verification.** Small CPU-only models are not an option. A local
deployment needs a GPU with about 24 GB of memory and a model of roughly 27–32B parameters.

## Consequences

- On a server without a suitable LLM, analyses still complete: matches show "Not reviewed by AI",
  and external search falls back to the title query.
- **Open:** run `llm_verification.py gemma3:27b qwen3:32b aya-expanse:32b` on the GPU machine and
  record the results here, before the demo. If a model also scores well on the negative
  categories, adopt it as the default.
- **Open:** the escalation model (`LLM_ESCALATION_MODEL`) is not implemented.
- **Open:** OpenAlex now needs a free API key. Without one, the shared daily budget runs out
  quickly. CORE returns full text only with a key.
