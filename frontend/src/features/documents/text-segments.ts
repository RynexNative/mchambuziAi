/**
 * Cut a document's text into consecutive segments at every span boundary, so each segment can be
 * styled by the spans covering it (excluded sections, matches...). Pure, so it is easy to test.
 */

export interface Span<T> {
  start: number;
  end: number;
  value: T;
}

export interface Segment<T> {
  start: number;
  end: number;
  text: string;
  /** Every span that covers this whole segment, in input order. */
  covering: T[];
}

export function segmentText<T>(text: string, spans: Span<T>[]): Segment<T>[] {
  const clamp = (n: number) => Math.max(0, Math.min(text.length, n));
  const valid = spans
    .map((span) => ({ ...span, start: clamp(span.start), end: clamp(span.end) }))
    .filter((span) => span.end > span.start);
  const cuts = new Set<number>([0, text.length]);
  for (const span of valid) {
    cuts.add(span.start);
    cuts.add(span.end);
  }
  const points = [...cuts].sort((a, b) => a - b);
  const segments: Segment<T>[] = [];
  for (let i = 0; i < points.length - 1; i += 1) {
    const start = points[i];
    const end = points[i + 1];
    segments.push({
      start,
      end,
      text: text.slice(start, end),
      covering: valid.filter((s) => s.start <= start && s.end >= end).map((s) => s.value),
    });
  }
  return segments;
}
