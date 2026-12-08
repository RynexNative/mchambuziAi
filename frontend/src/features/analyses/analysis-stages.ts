import type { AppMessages } from "../../i18n/messages/app-en";
import type { Analysis } from "../../types/contracts";

export const isFinished = (analysis: Analysis): boolean =>
  analysis.status === "completed" || analysis.status === "failed";

/** Progress is polled every few seconds while the job runs. */
export const ANALYSIS_POLL_MS = 2500;

/** Pipeline stages in the order the worker runs them (backend/app/workers/analysis.py). */
export const STAGES = [
  "exact",
  "semantic",
  "external",
  "merging",
  "verification",
  "summary",
] as const;
export type Stage = (typeof STAGES)[number];

export function isStage(value: string | null): value is Stage {
  return value !== null && (STAGES as readonly string[]).includes(value);
}

export function stageLabel(
  analysis: Pick<Analysis, "status" | "stage">,
  text: AppMessages["progress"]["stages"],
): string {
  if (analysis.status === "queued") return text.queued;
  if (analysis.status === "completed") return text.done;
  return isStage(analysis.stage) ? text[analysis.stage] : text.queued;
}
