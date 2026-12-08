import { Link } from "react-router";
import { Badge } from "../../components/ui/badge";
import { Table, Td, Th } from "../../components/ui/table";
import { useLanguage } from "../../i18n/use-language";
import { formatDateTime, formatRelative } from "../../lib/format";
import type { Document } from "../../types/contracts";
import { DocumentStatusBadge, FileTypeIcon } from "./document-labels";
import { documentPath, pagesLabel } from "./document-format";

/**
 * Documents as a table. `ownerName` adds an "Uploaded by" column (admins); `categoryName` adds
 * a "Category" column; `inLibrary` (the library page) drops the redundant "In library" badge.
 */
export function DocumentTable({
  documents,
  ownerName,
  categoryName,
  inLibrary = false,
}: {
  documents: Document[];
  ownerName?: (userId: string) => string;
  categoryName?: (categoryId: string | null) => string;
  inLibrary?: boolean;
}) {
  const { messages, language } = useLanguage();
  const text = messages.app.documents;
  return (
    <Table>
      <thead>
        <tr>
          <Th>{text.columns.title}</Th>
          {ownerName && <Th>{text.columns.by}</Th>}
          {categoryName && <Th>{messages.app.library.category}</Th>}
          <Th>{text.columns.uploaded}</Th>
          <Th className="hidden lg:table-cell">{text.columns.language}</Th>
          <Th className="hidden lg:table-cell">{text.columns.pages}</Th>
          <Th>{text.columns.status}</Th>
        </tr>
      </thead>
      <tbody>
        {documents.map((document) => (
          <tr key={document.id} className="transition-colors hover:bg-tint/50">
            <Td>
              <div className="flex items-center gap-3">
                <FileTypeIcon document={document} />
                <div className="min-w-0">
                  <Link
                    to={documentPath(document)}
                    className="block max-w-md truncate font-medium text-ink-950 hover:text-brand-600 hover:underline"
                  >
                    {document.title}
                  </Link>
                  <p className="flex items-center gap-2 truncate text-xs text-ink-400">
                    {document.filename}
                    {document.in_repository && !inLibrary && (
                      <Badge tone="brand">{text.inRepository}</Badge>
                    )}
                  </p>
                </div>
              </div>
            </Td>
            {ownerName && <Td className="text-ink-600">{ownerName(document.uploaded_by)}</Td>}
            {categoryName && <Td className="text-ink-600">{categoryName(document.category_id)}</Td>}
            <Td className="whitespace-nowrap text-ink-600">
              <time
                dateTime={document.created_at}
                title={formatDateTime(document.created_at, language)}
              >
                {formatRelative(document.created_at, language)}
              </time>
            </Td>
            <Td className="hidden text-ink-600 lg:table-cell">
              {document.language ? messages.app.languages[document.language] : "—"}
            </Td>
            <Td className="hidden whitespace-nowrap text-ink-600 lg:table-cell">
              {pagesLabel(document, text, language)}
            </Td>
            <Td>
              <DocumentStatusBadge status={document.status} />
            </Td>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
