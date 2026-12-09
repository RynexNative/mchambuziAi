import { ChevronRight, ScanSearch } from "lucide-react";
import { Link } from "react-router";
import { documentsApi } from "../../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { Table, Td, Th } from "../../components/ui/table";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { formatDateTime } from "../../lib/format";
import { routes } from "../../lib/routes";
import { AnalysisStatusBadge } from "../analyses/analysis-labels";
import { ANALYSIS_POLL_MS, isFinished, stageLabel } from "../analyses/analysis-stages";

/** Every analysis of one document, newest first. Running ones refresh on their own. */
export function DocumentAnalyses({ documentId, version }: { documentId: string; version: number }) {
  const { messages, language } = useLanguage();
  const text = messages.app;
  const analyses = useResource(
    `analyses:${documentId}:${version}`,
    (signal) => documentsApi.analyses(documentId, { signal }),
    { pollEvery: (list) => (list.every(isFinished) ? null : ANALYSIS_POLL_MS) },
  );

  if (analyses.error) {
    return (
      <div className="p-5">
        <ErrorState error={analyses.error} onRetry={analyses.reload} />
      </div>
    );
  }
  if (!analyses.data) return <LoadingState />;
  if (analyses.data.length === 0) {
    return <EmptyState icon={ScanSearch}>{text.document.noAnalyses}</EmptyState>;
  }
  return (
    <Table>
      <thead>
        <tr>
          <Th>{text.document.analysedOn}</Th>
          <Th>{text.documents.columns.status}</Th>
          <Th className="hidden sm:table-cell" />
          <Th>
            <span className="sr-only">{text.document.viewResults}</span>
          </Th>
        </tr>
      </thead>
      <tbody>
        {analyses.data.map((analysis) => (
          <tr key={analysis.id} className="transition-colors hover:bg-tint/50">
            <Td className="whitespace-nowrap text-ink-800">
              {formatDateTime(analysis.created_at, language)}
            </Td>
            <Td>
              <AnalysisStatusBadge status={analysis.status} />
            </Td>
            <Td className="hidden text-ink-400 sm:table-cell">
              {isFinished(analysis)
                ? ""
                : `${stageLabel(analysis, text.progress.stages)} · ${analysis.progress}%`}
            </Td>
            <Td className="text-right">
              <Link
                to={routes.analysis(analysis.id)}
                className="inline-flex items-center gap-1 text-sm font-semibold text-brand-600 hover:underline"
              >
                {text.document.viewResults}
                <ChevronRight aria-hidden="true" className="size-4" />
              </Link>
            </Td>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
