import { ArrowLeft, LoaderCircle, Play, Upload } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { documentsApi } from "../../api/endpoints";
import { errorText } from "../../api/error-text";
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
import { pagesLabel, PROCESSING_POLL_MS } from "./document-format";
import { ExtractedText } from "./extracted-text";
import { RepositoryToggle } from "./repository-toggle";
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

  const back = (
    <Link
      to={routes.documents}
      className="inline-flex items-center gap-1 text-sm text-ink-400 hover:text-ink-950"
    >
      <ArrowLeft aria-hidden="true" className="size-4" />
      {text.nav.documents}
    </Link>
  );

  if (document.error) {
    return (
      <>
        <PageHeader title={text.nav.documents} back={back} />
        <ErrorState error={document.error} onRetry={document.reload} />
      </>
    );
  }
  if (!document.data) return <LoadingState />;
  const doc = document.data;

  const startAnalysis = async () => {
    setStarting(true);
    try {
      const analysis = await documentsApi.startAnalysis(doc.id);
      toast(text.document.started);
      setAnalysesVersion((v) => v + 1);
      navigate(routes.analysis(analysis.id));
    } catch (caught) {
      toast(errorText(caught, text.states), "error");
      setStarting(false);
    }
  };

  return (
    <>
      <PageHeader
        back={back}
        title={doc.title}
        actions={
          <>
            {isInstitutionAdmin(me) && (
              <RepositoryToggle document={doc} onChanged={document.setData} />
            )}
            {doc.status === "extracted" && (
              <Button size="md" busy={starting} onClick={startAnalysis}>
                <Play aria-hidden="true" className="size-4" />
                {starting ? text.document.starting : text.document.startAnalysis}
              </Button>
            )}
          </>
        }
      />

      <Card className="mb-6 p-5">
        <dl className="grid grid-cols-2 gap-5 md:grid-cols-5">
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
          <Card>
            <CardHeader title={text.document.analyses} />
            <DocumentAnalyses documentId={doc.id} version={analysesVersion} />
          </Card>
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

      {reuploading && (
        <UploadDialog
          upload={documentsApi.upload}
          onClose={() => setReuploading(false)}
          onUploaded={(uploaded) => {
            setReuploading(false);
            toast(text.upload.done);
            navigate(routes.document(uploaded.id));
          }}
        />
      )}
    </>
  );
}
