# eval/

Evaluation tooling, kept out of the backend image so heavy ML dependencies stay here.

## Embedding benchmark (Phase 0)

Chooses the embedding model for paraphrase and cross-lingual detection (CLAUDE.md section 6) by measuring,
not assuming.

- **Data:** `benchmark/jozi_za_sentensi.csv`, 600 EN↔SW academic sentence pairs: 100 easy pairs plus
  100 groups of 5 near-identical sentences (negation, numbers, who-did-what, direction, ...). The Kiswahili is an
  AI draft until a Kiswahili reviewer checks it (see `benchmark/MAELEKEZO_KWA_MKAGUZI.md`).
- **Test:** each model embeds all sentences. For every English sentence we ask which of the 100
  Kiswahili sentences is closest (and the reverse). We report Recall@1/@5, MRR, cosine distributions
  for translations vs. the hardest wrong match, and the threshold that best separates them.
- **Code:** `embedding_benchmark/` (`pairs` → `metrics` → `benchmark` → `report`). Metrics are pure
  numpy and unit-tested without downloading any model.

```bash
make benchmark                 # refuses to run until every pair is reviewed
make benchmark-provisional     # runs on drafts; output is marked PROVISIONAL
make benchmark BENCHMARK_MODELS="BAAI/bge-m3 intfloat/multilingual-e5-large"
```

Results go to `benchmark/results/` as `.json` (full) and `.md` (summary for the ADR).
The first run downloads PyTorch (CPU) and the models (~2 GB each) into `~/.cache/huggingface`.

Not handled yet: models that need input prefixes (e.g. `multilingual-e5` wants `query:` / `passage:`).
