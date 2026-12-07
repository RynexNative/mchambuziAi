import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router";
import { analysesApi, documentsApi } from "../../api/endpoints";
import { ErrorState, LoadingState } from "../../components/feedback/states";
import { PageHeader } from "../../components/ui/page-header";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { formatDateTime } from "../../lib/format";
import { routes } from "../../lib/routes";
import { AnalysisStatusBadge } from "./analysis-labels";
import { ANALYSIS_POLL_MS, isFinished } from "./analysis-stages";
import { ProgressView } from "./progress-view";
import { ReportView } from "./report/report-view";

/** One analysis: progress while it runs, the report once it has completed. */
export function AnalysisPage() {
  const { analysisId = "" } = useParams();
  const { messages, language } = useLanguage();
  const text = messages.app;

  const analysis = useResource(
    `analysis:${analysisId}`,
    (signal) => analysesApi.get(analysisId, { signal }),
    { pollEvery: (a) => (isFinished(a) ? null : ANALYSIS_POLL_MS) },
  );
  const documentId = analysis.data?.document_id ?? null;
  const document = useResource(documentId && `document:${documentId}`, (signal) =>
    documentsApi.get(documentId ?? "", { signal }),
  );

  if (analysis.error) return <ErrorState error={analysis.error} onRetry={analysis.reload} />;
  if (!analysis.data) return <LoadingState />;
  const current = analysis.data;

  return (
    <>
      <PageHeader
        back={
          documentId && (
            <Link
              to={routes.document(documentId)}
              className="inline-flex items-center gap-1 text-sm text-ink-400 hover:text-ink-950"
            >
              <ArrowLeft aria-hidden="true" className="size-4" />
              {document.data?.title ?? text.nav.documents}
            </Link>
          )
        }
        title={current.status === "completed" ? text.report.title : text.progress.title}
        lead={
          <span className="inline-flex flex-wrap items-center gap-2">
            <AnalysisStatusBadge status={current.status} />
            {formatDateTime(current.created_at, language)}
          </span>
        }
      />
      {current.status === "completed" ? (
        <ReportView analysis={current} />
      ) : (
        <ProgressView analysis={current} />
      )}
    </>
  );
}
