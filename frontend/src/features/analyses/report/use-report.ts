import { useCallback } from "react";
import { allMatches, analysesApi, documentsApi } from "../../../api/endpoints";
import { useResource } from "../../../hooks/use-resource";
import type { Analysis, Match, Report } from "../../../types/contracts";
import type { SourceRow } from "./report-model";

export interface ReportData {
  report: Report;
  matches: Match[];
  text: string;
}

/**
 * Everything the report screen shows, plus the reviewer's actions. Each action saves on the
 * server first, then updates the screen with the recomputed report.
 */
export function useReport(analysis: Analysis) {
  const data = useResource<ReportData>(`report:${analysis.id}`, async (signal) => {
    const [report, matches, text] = await Promise.all([
      analysesApi.report(analysis.id, { signal }),
      allMatches(analysis.id, signal),
      documentsApi.text(analysis.document_id, { signal }),
    ]);
    return { report, matches, text: text.text };
  });
  const { data: current, setData } = data;

  const setMatchExcluded = useCallback(
    async (match: Match, excluded: boolean) => {
      if (!current) return;
      const updated = await analysesApi.setMatchExcluded(analysis.id, match.id, excluded);
      const report = await analysesApi.report(analysis.id);
      setData({
        ...current,
        report,
        matches: current.matches.map((m) => (m.id === updated.id ? updated : m)),
      });
    },
    [analysis.id, current, setData],
  );

  const setSourceExcluded = useCallback(
    async (source: SourceRow, excluded: boolean) => {
      if (!current) return;
      const report = await analysesApi.setSourceExcluded(analysis.id, {
        source_type: source.source_type,
        source_ref: source.source_ref,
        excluded,
      });
      const ids = new Set(source.matches.map((m) => m.id));
      setData({
        ...current,
        report,
        matches: current.matches.map((m) =>
          ids.has(m.id) ? { ...m, excluded_by_user: excluded } : m,
        ),
      });
    },
    [analysis.id, current, setData],
  );

  /** Put every excluded match back, one source at a time (the API has no bulk reset). */
  const includeAll = useCallback(async () => {
    if (!current) return;
    const excludedSources = new Map<string, Match>();
    for (const m of current.matches) {
      if (m.excluded_by_user) excludedSources.set(`${m.source_type}|${m.source_ref}`, m);
    }
    let report = current.report;
    for (const m of excludedSources.values()) {
      report = await analysesApi.setSourceExcluded(analysis.id, {
        source_type: m.source_type,
        source_ref: m.source_ref,
        excluded: false,
      });
    }
    setData({
      ...current,
      report,
      matches: current.matches.map((m) => ({ ...m, excluded_by_user: false })),
    });
  }, [analysis.id, current, setData]);

  return { ...data, setMatchExcluded, setSourceExcluded, includeAll };
}
