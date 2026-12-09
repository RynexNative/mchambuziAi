/** The AI overview stored in `config_snapshot.summary` (backend/app/llm/summary.py). */
export type SummaryStatus = "completed" | "invalid" | "unavailable" | "not_needed";

export interface ReportSummary {
  status: SummaryStatus;
  overview: string | null;
  points: string[];
  model: string | null;
  /** The score the overview was written for. */
  similarityPercent: number | null;
}

const STATUSES: SummaryStatus[] = ["completed", "invalid", "unavailable", "not_needed"];

/** Null for analyses from before the overview existed. */
export function readSummary(snapshot: Record<string, unknown>): ReportSummary | null {
  const raw = snapshot.summary;
  if (!raw || typeof raw !== "object") return null;
  const value = raw as Record<string, unknown>;
  const status = STATUSES.find((s) => s === value.status);
  if (!status) return null;
  return {
    status,
    overview: typeof value.overview === "string" ? value.overview : null,
    points: Array.isArray(value.points)
      ? value.points.filter((p): p is string => typeof p === "string")
      : [],
    model: typeof value.model === "string" ? value.model : null,
    similarityPercent:
      typeof value.similarity_percent === "number" ? value.similarity_percent : null,
  };
}
