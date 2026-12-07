import { Library, Upload } from "lucide-react";
import { useState } from "react";
import { repositoryApi } from "../../api/endpoints";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { Pager } from "../../components/ui/pager";
import { useResource } from "../../hooks/use-resource";
import { useMessages } from "../../i18n/use-language";
import { anyProcessing, PROCESSING_POLL_MS } from "../documents/document-format";
import { DocumentTable } from "../documents/document-table";
import { UploadDialog } from "../documents/upload-dialog";

const PAGE_SIZE = 25;

/** Past theses used as comparison sources for the institution (admins only). */
export function RepositoryPage() {
  const messages = useMessages().app;
  const text = messages.repository;
  const toast = useToast();
  const [offset, setOffset] = useState(0);
  const [uploading, setUploading] = useState(false);

  const documents = useResource(
    `repository:${offset}`,
    (signal) => repositoryApi.list({ offset, limit: PAGE_SIZE }, { signal }),
    { pollEvery: (list) => (anyProcessing(list) ? PROCESSING_POLL_MS : null) },
  );

  return (
    <>
      <PageHeader
        title={text.title}
        lead={text.lead}
        actions={
          <Button size="md" onClick={() => setUploading(true)}>
            <Upload aria-hidden="true" className="size-4" />
            {text.upload}
          </Button>
        }
      />
      <Alert tone="info" className="mb-4">
        {text.indexing}
      </Alert>
      <Card>
        {documents.error ? (
          <div className="p-5">
            <ErrorState error={documents.error} onRetry={documents.reload} />
          </div>
        ) : !documents.data ? (
          <LoadingState />
        ) : documents.data.length === 0 && offset === 0 ? (
          <EmptyState icon={Library}>{text.empty}</EmptyState>
        ) : (
          <>
            <DocumentTable documents={documents.data} />
            <Pager
              offset={offset}
              limit={PAGE_SIZE}
              count={documents.data.length}
              onChange={setOffset}
            />
          </>
        )}
      </Card>
      {uploading && (
        <UploadDialog
          forRepository
          upload={repositoryApi.upload}
          onClose={() => setUploading(false)}
          onUploaded={() => {
            setUploading(false);
            toast(messages.document.added);
            setOffset(0);
            documents.reload();
          }}
        />
      )}
    </>
  );
}
