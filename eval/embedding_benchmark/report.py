"""Turn benchmark results into JSON (for machines) and Markdown (for the ADR)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from embedding_benchmark.benchmark import ModelResult
from embedding_benchmark.metrics import Distribution

MAX_MISSES_SHOWN = 10


@dataclass(frozen=True)
class DatasetInfo:
    path: str
    sha256: str
    pairs_used: int
    rejected: int
    pending_review: int


@dataclass(frozen=True)
class RunReport:
    created_at: str  # ISO 8601, UTC
    device: str
    dataset: DatasetInfo
    results: tuple[ModelResult, ...]

    @property
    def provisional(self) -> bool:
        """True when some translations are unreviewed AI drafts. Do not base decisions on it."""
        return self.dataset.pending_review > 0


def to_json(report: RunReport) -> str:
    data = asdict(report)
    data["provisional"] = report.provisional
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def to_markdown(report: RunReport) -> str:
    lines = [f"# Embedding benchmark: EN <-> SW ({report.created_at})", ""]
    if report.provisional:
        lines += [
            f"> **PROVISIONAL.** {report.dataset.pending_review} pairs are unreviewed AI drafts. "
            "Do not choose a model from this run.",
            "",
        ]
    ds = report.dataset
    lines += [
        f"Dataset: `{ds.path}` (sha256 `{ds.sha256[:12]}`), {ds.pairs_used} pairs used, "
        f"{ds.rejected} rejected by the reviewer. Device: `{report.device}`.",
        "",
        *_summary_table(report.results),
        "",
        "Recall@1 = share of sentences whose true translation is the closest of all candidates. "
        "Best threshold = cosine value that best separates translations from non-translations "
        "(max TPR - FPR).",
        "",
    ]
    for result in report.results:
        lines += _model_section(result)
    return "\n".join(lines)


def _summary_table(results: tuple[ModelResult, ...]) -> list[str]:
    rows = [
        "| Model | Dim | EN→SW R@1 | SW→EN R@1 | EN→SW R@5 | MRR | "
        "Pos. cosine mean | Hardest neg. mean | Best threshold (TPR / FPR) | Encode s |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        m = r.metrics
        t = m.best_threshold
        rows.append(
            f"| `{r.model.name}` | {r.model.dimension} | {_pct(m.en_to_sw.recall_at_1)} | "
            f"{_pct(m.sw_to_en.recall_at_1)} | {_pct(m.en_to_sw.recall_at_5)} | "
            f"{m.en_to_sw.mrr:.3f} | {m.positives.mean:.3f} | {m.hardest_negatives.mean:.3f} | "
            f"{t.threshold:.3f} ({_pct(t.true_positive_rate)} / {_pct(t.false_positive_rate)}) | "
            f"{r.encode_seconds:.1f} |"
        )
    return rows


def _model_section(result: ModelResult) -> list[str]:
    m = result.metrics
    lines = [
        f"## `{result.model.name}`",
        "",
        f"Revision `{result.model.revision}`, dimension {result.model.dimension}.",
        "",
        "| Cosine | min | p5 | median | p95 | max |",
        "|---|---|---|---|---|---|",
        _dist_row("Translations", m.positives),
        _dist_row("Hardest wrong match", m.hardest_negatives),
        "",
        "| Threshold | Translations kept (TPR) | Non-translations passed (FPR) |",
        "|---|---|---|",
        *(
            f"| {r.threshold:.2f} | {_pct(r.true_positive_rate)} | "
            f"{_pct(r.false_positive_rate, digits=2)} |"
            for r in m.at_thresholds
        ),
        "",
        "Recall@1 by domain (EN→SW): "
        + ", ".join(f"{d} {_pct(v)}" for d, v in result.recall_at_1_by_domain.items()),
        "",
        "Recall@1 by difficulty (EN→SW): "
        + ", ".join(f"{d} {_pct(v)}" for d, v in result.recall_at_1_by_difficulty.items()),
        "",
    ]
    if result.misses:
        in_group = sum(m.same_group for m in result.misses)
        lines += [
            f"Misses EN→SW: {len(result.misses)}, of which {in_group} confused a sentence with "
            f"a near-identical one from its own group (first {MAX_MISSES_SHOWN} shown):",
            "",
        ]
        lines += [
            f"- `{x.pair_id}` → `{x.predicted_pair_id}`: {x.english} ⇢ {x.predicted_kiswahili}"
            for x in result.misses[:MAX_MISSES_SHOWN]
        ]
        lines.append("")
    return lines


def _dist_row(label: str, d: Distribution) -> str:
    values = (d.minimum, d.p5, d.p50, d.p95, d.maximum)
    return f"| {label} | " + " | ".join(f"{v:.3f}" for v in values) + " |"


def _pct(value: float, digits: int = 0) -> str:
    return f"{value * 100:.{digits}f}%"
