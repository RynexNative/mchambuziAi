import { FileText, Upload } from "lucide-react";
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { documentsApi } from "../../api/endpoints";
import { EmptyState, ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { FilterSelect } from "../../components/form/fields";
import { Button } from "../../components/ui/button";
import { Card } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { Pager } from "../../components/ui/pager";
import { useResource } from "../../hooks/use-resource";
import { useMessages } from "../../i18n/use-language";
import { routes } from "../../lib/routes";
import { displayName, usePeople } from "../admin/use-people";
import { isInstitutionAdmin } from "../auth/roles";
import { useMe } from "../auth/use-auth";
import { anyProcessing, PROCESSING_POLL_MS } from "./document-format";
import { DocumentTable } from "./document-table";
import { UploadDialog } from "./upload-dialog";

const PAGE_SIZE = 25;

/** Home for lecturers and admins: documents, newest first, with Upload. */
export function DocumentsPage() {
  const me = useMe();
  const messages = useMessages().app;
  const text = messages.documents;
  const admin = isInstitutionAdmin(me);
  const navigate = useNavigate();
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const uploadedBy = params.get("uploaded_by") ?? undefined;
  const [offset, setOffset] = useState(0);
  const [uploading, setUploading] = useState(false);
  const { people, byId } = usePeople(admin);

  const documents = useResource(
    `documents:${offset}:${uploadedBy ?? ""}`,
    (signal) =>
      documentsApi.list({ offset, limit: PAGE_SIZE, uploaded_by: uploadedBy }, { signal }),
    { pollEvery: (list) => (anyProcessing(list) ? PROCESSING_POLL_MS : null) },
  );

  const filterByPerson = (userId: string) => {
    setOffset(0);
    setParams(userId ? { uploaded_by: userId } : {});
  };

  return (
    <>
      <PageHeader
        title={admin ? text.titleAdmin : text.title}
        lead={admin ? text.leadAdmin : text.lead}
        actions={
          <Button size="md" onClick={() => setUploading(true)}>
            <Upload aria-hidden="true" className="size-4" />
            {text.upload}
          </Button>
        }
      />
      <Card>
        {admin && (
          <div className="flex flex-wrap gap-3 border-b border-line px-5 py-3">
            <FilterSelect
              label={text.person}
              value={uploadedBy ?? ""}
              onChange={(event) => filterByPerson(event.target.value)}
              className="w-full sm:w-72"
            >
              <option value="">{text.allPeople}</option>
              {people.map((person) => (
                <option key={person.id} value={person.id}>
                  {displayName(person)}
                </option>
              ))}
            </FilterSelect>
          </div>
        )}
        {documents.error ? (
          <div className="p-5">
            <ErrorState error={documents.error} onRetry={documents.reload} />
          </div>
        ) : !documents.data ? (
          <LoadingState />
        ) : documents.data.length === 0 && offset === 0 ? (
          <EmptyState
            icon={FileText}
            action={
              <Button onClick={() => setUploading(true)}>
                <Upload aria-hidden="true" className="size-4" />
                {text.upload}
              </Button>
            }
          >
            {text.empty}
          </EmptyState>
        ) : (
          <>
            <DocumentTable
              documents={documents.data}
              ownerName={admin ? (id) => displayName(byId.get(id)) : undefined}
            />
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
          upload={documentsApi.upload}
          onClose={() => setUploading(false)}
          onUploaded={(document) => {
            toast(messages.upload.done);
            navigate(routes.document(document.id));
          }}
        />
      )}
    </>
  );
}
