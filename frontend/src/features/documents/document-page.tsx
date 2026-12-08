import { ArrowLeft, LoaderCircle, Play, Upload } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { documentsApi, repositoryApi } from "../../api/endpoints";
import { Alert, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { formatDateTime } from "../../lib/format";
import { routes } from "../../lib/routes";
import { isInstitutionAdmin } from "../auth/roles";
import { useMe } from "../auth/use-auth";
import { DocumentAnalyses } from "./document-analyses";
import { DocumentStatusBadge } from "./document-labels";
import { documentPath, pagesLabel, PROCESSING_POLL_MS } from "./document-format";
import { ExtractedText } from "./extracted-text";
import { RepositoryToggle } from "./repository-toggle";
import { StartAnalysisDialog } from "../analyses/start-analysis-dialog";
import { UploadDialog } from "./upload-dialog";

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-semibold tracking-wide text-ink-400 uppercase">{label}</dt>
      <dd className="mt-1 text-sm text-ink-800">{children}</dd>
    </div>
  );
}

export function DocumentPage() {
  const { documentId = "" } = useParams();
  const me = useMe();
  const { messages, language } = useLanguage();
  const text = messages.app;
  const toast = useToast();
  const navigate = useNavigate();
  const [starting, setStarting] = useState(false);
  const [showText, setShowText] = useState(false);
  const [reuploading, setReuploading] = useState(false);
  const [analysesVersion, setAnalysesVersion] = useState(0);

  const document = useResource(
    `document:${documentId}`,
    (signal) => documentsApi.get(documentId, { signal }),
    { pollEvery: (doc) => (doc.status === "uploaded" ? PROCESSING_POLL_MS : null) },
  );
  // Library categories are an admin matter; lecturers never load them.
  const admin = isInstitutionAdmin(me);
  const categories = useResource(admin ? "library-categories" : null, (signal) =>
    repositoryApi.categories({ signal }),
  );

  const checksLabel = isInstitutionAdmin(me) ? text.nav.documentsAdmin : text.nav.documents;
  // A thesis uploaded straight into the thesis library belongs to the library page.
  const library = document.data?.purpose === "library";
  const back = (
    <Link
      to={library ? routes.repository : routes.documents}
      className="inline-flex items-center gap-1 text-sm text-ink-400 hover:text-ink-950"
    >
      <ArrowLeft aria-hidden="true" className="size-4" />
      {library ? text.nav.repository : checksLabel}
    </Link>
  );

  if (document.error) {
    return (
      <>
        <PageHeader title={checksLabel} back={back} />
        <ErrorState error={document.error} onRetry={document.reload} />
      </>
    );
  }
  if (!document.data) return <LoadingState />;
  const doc = document.data;

  return (
    <>
      <PageHeader
        back={back}
        title={doc.title}
        actions={
          <>
            {isInstitutionAdmin(me) && (
              <RepositoryToggle
                document={doc}
                categories={categories.data}
                onChanged={(changed) => {
                  document.setData(changed);
                  categories.reload(); // counts per category changed
                }}
              />
            )}
            {doc.status === "extracted" && !library && (
              <Button size="md" onClick={() => setStarting(true)}>
                <Play aria-hidden="true" className="size-4" />
                {text.document.startAnalysis}
              </Button>
            )}
          </>
        }
      />

      <Card className="mb-6 p-5">
        <dl className="grid grid-cols-2 gap-5 md:grid-cols-3 xl:grid-cols-6">
          <Fact label={text.document.file}>
            <span className="break-all">{doc.filename}</span>
          </Fact>
          <Fact label={text.document.uploadedOn}>{formatDateTime(doc.created_at, language)}</Fact>
          <Fact label={text.document.language}>
            {doc.language ? text.languages[doc.language] : "—"}
          </Fact>
          <Fact label={text.document.pages}>{pagesLabel(doc, text.documents, language)}</Fact>
          <Fact label={text.documents.columns.status}>
            <span className="flex flex-wrap gap-1.5">
              <DocumentStatusBadge status={doc.status} />
              {doc.in_repository && <Badge tone="brand">{text.documents.inRepository}</Badge>}
            </span>
          </Fact>
          {admin && doc.category_id && (
            <Fact label={text.library.category}>
              {categories.data?.find((c) => c.id === doc.category_id)?.name ?? "…"}
            </Fact>
          )}
        </dl>
      </Card>

      {doc.status === "uploaded" && (
        <Alert tone="info" className="mb-6">
          <span className="inline-flex items-center gap-2">
            <LoaderCircle aria-hidden="true" className="size-4 animate-spin" />
            {text.document.reading}
          </span>
        </Alert>
      )}

      {doc.status === "failed" && (
        <Alert
          tone="error"
          title={text.document.failedTitle}
          className="mb-6"
          action={
            <Button variant="outline" size="xs" onClick={() => setReuploading(true)}>
              <Upload aria-hidden="true" className="size-3.5" />
              {text.document.uploadAgain}
            </Button>
          }
        >
          {doc.error}
        </Alert>
      )}

      {doc.status === "extracted" && (
        <div className="flex flex-col gap-6">
          {library ? (
            <Alert tone="info">{text.document.libraryNote}</Alert>
          ) : (
            <Card>
              <CardHeader title={text.document.analyses} />
              <DocumentAnalyses documentId={doc.id} version={analysesVersion} />
            </Card>
          )}
          <Card>
            <CardHeader
              title={text.document.text}
              actions={
                <Button
                  variant="ghost"
                  size="xs"
                  onClick={() => setShowText((v) => !v)}
                  aria-expanded={showText}
                >
                  {showText ? text.document.hideText : text.document.showText}
                </Button>
              }
            />
            {showText && (
              <div className="p-5">
                <ExtractedText documentId={doc.id} />
              </div>
            )}
          </Card>
        </div>
      )}

      {starting && (
        <StartAnalysisDialog
          documentId={doc.id}
          onClose={() => setStarting(false)}
          onStarted={(analysis) => {
            setAnalysesVersion((v) => v + 1);
            navigate(routes.analysis(analysis.id));
          }}
        />
      )}

      {reuploading && (
        <UploadDialog
          forRepository={library}
          categories={categories.data}
          defaultCategory={doc.category_id}
          upload={library ? repositoryApi.upload : documentsApi.upload}
          onClose={() => setReuploading(false)}
          onUploaded={(uploaded) => {
            setReuploading(false);
            toast(text.upload.done);
            navigate(documentPath(uploaded));
          }}
        />
      )}
    </>
  );
}
