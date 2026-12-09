/**
 * Pure report logic: which matches count, how sources are numbered, and links to sources.
 * Mirrors backend/app/detection/scoring.py and app/reports/pdf_context.py.
 */
import type { Match, MatchType, Report, SourceType } from "../../../types/contracts";

/** Only these verdicts count toward the score (CLAUDE.md section 9, Report.matches). */
export function countsTowardScore(match: Match): boolean {
  return (
    (match.verdict === "plagiarism" || match.verdict === "unverified") && !match.excluded_by_user
  );
}

/** Set aside by the AI: cited, common phrase or not a real match. Shown only on request. */
export function setAsideByAi(match: Match): boolean {
  return match.verdict !== "plagiarism" && match.verdict !== "unverified";
}

export type SourceKey = string;
export const sourceKey = (m: { source_type: SourceType; source_ref: string }): SourceKey =>
  `${m.source_type}|${m.source_ref}`;

export interface SourceRow {
  key: SourceKey;
  number: number;
  source_type: SourceType;
  source_ref: string;
  title: string | null;
  matchedWords: number;
  percent: number;
  matches: Match[];
  /** Every match of the source is excluded by the reviewer. */
  excluded: boolean;
}

/**
 * One row per source that has matches the reviewer may act on. Sources in the report keep its
 * order (largest share first) and its numbers; excluded sources follow, so they can be included
 * again.
 */
export function sourceRows(report: Report, matches: Match[]): SourceRow[] {
  const reviewable = matches.filter((m) => !setAsideByAi(m));
  const byKey = new Map<SourceKey, Match[]>();
  for (const match of reviewable) {
    const key = sourceKey(match);
    byKey.set(key, [...(byKey.get(key) ?? []), match]);
  }
  const rows: SourceRow[] = [];
  const seen = new Set<SourceKey>();
  const add = (key: SourceKey, summary?: Report["by_source"][number]) => {
    const group = byKey.get(key) ?? [];
    const first = group[0];
    if (!first && !summary) return;
    seen.add(key);
    rows.push({
      key,
      number: rows.length + 1,
      source_type: summary?.source_type ?? first.source_type,
      source_ref: summary?.source_ref ?? first.source_ref,
      title: summary?.source_title ?? first?.source_title ?? null,
      matchedWords: summary?.matched_words ?? 0,
      percent: summary?.percent ?? 0,
      matches: group,
      excluded: group.length > 0 && group.every((m) => m.excluded_by_user),
    });
  };
  for (const summary of report.by_source) add(sourceKey(summary), summary);
  for (const key of byKey.keys()) if (!seen.has(key)) add(key);
  return rows;
}

const DOI = /^10\.\d{4,9}\/\S+$/i;

/** Where a source can be opened: DOI -> doi.org, URL as is, repository documents have no link. */
export function sourceLink(type: SourceType, ref: string): string | null {
  if (type === "repository") return null;
  const value = ref.trim();
  if (DOI.test(value)) return `https://doi.org/${value}`;
  if (/^doi:/i.test(value) && DOI.test(value.slice(4))) return `https://doi.org/${value.slice(4)}`;
  if (/^https?:\/\//i.test(value)) return value;
  return null;
}

/** When matches of several types overlap, the strongest type is shown. */
const TYPE_PRECEDENCE: MatchType[] = ["exact", "translation", "paraphrase"];

export function strongestType(matches: Match[]): MatchType | null {
  return TYPE_PRECEDENCE.find((type) => matches.some((m) => m.match_type === type)) ?? null;
}

export function excludedCount(matches: Match[]): number {
  return matches.filter((m) => m.excluded_by_user).length;
}

/**
 * Comment numbers, as in the AI overview (backend/app/llm/summary.py): every match the AI did
 * not set aside, in document order. A match the reviewer excludes keeps its number.
 */
export function commentNumbers(matches: Match[]): Map<string, number> {
  const numbered = matches
    .filter((m) => !setAsideByAi(m))
    .sort(
      (a, b) =>
        a.start_char - b.start_char ||
        a.end_char - b.end_char ||
        (a.id < b.id ? -1 : a.id > b.id ? 1 : 0),
    );
  return new Map(numbered.map((m, index) => [m.id, index + 1]));
}

export function wordCount(text: string): number {
  return text.split(/\s+/).filter(Boolean).length;
}

/**
 * Vertical positions for margin comments, Word style: each comment sits level with its passage
 * unless that would overlap the one above. The selected comment keeps its place and the others
 * move around it.
 */
export function placeComments(
  anchors: number[],
  heights: number[],
  selected: number,
  gap: number,
): number[] {
  const tops = [...anchors];
  const pin = selected >= 0 ? selected : 0;
  for (let i = pin + 1; i < tops.length; i++) {
    tops[i] = Math.max(anchors[i], tops[i - 1] + heights[i - 1] + gap);
  }
  for (let i = pin - 1; i >= 0; i--) {
    tops[i] = Math.min(anchors[i], tops[i + 1] - heights[i] - gap);
  }
  // Pushed above the page: move everything down again, in order.
  for (let i = 0; i < tops.length; i++) {
    const floor = i === 0 ? 0 : tops[i - 1] + heights[i - 1] + gap;
    tops[i] = Math.max(tops[i], floor);
  }
  return tops;
}

/** Scroll the page to a passage's highlight. */
export function scrollToPassage(id: string) {
  document.getElementById(`hl-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
}
