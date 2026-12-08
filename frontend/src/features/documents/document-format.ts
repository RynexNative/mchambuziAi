import type { AppMessages } from "../../i18n/messages/app-en";
import { fill, formatNumber } from "../../lib/format";
import { routes } from "../../lib/routes";
import type { Document } from "../../types/contracts";

/** Where a document opens: theses uploaded straight into the library live under the library. */
export function documentPath(document: Pick<Document, "id" | "purpose">): string {
  return document.purpose === "library"
    ? routes.libraryDocument(document.id)
    : routes.document(document.id);
}

/** "12 pages (3 read by OCR)"; DOCX files have no pages, so "—". */
export function pagesLabel(
  document: Document,
  text: AppMessages["documents"],
  language: "en" | "sw",
): string {
  if (document.page_count === null) return "—";
  const count = formatNumber(document.page_count, language);
  const one = document.page_count === 1;
  return document.ocr_page_count > 0
    ? fill(one ? text.pageOcr : text.pagesOcr, {
        count,
        ocr: formatNumber(document.ocr_page_count, language),
      })
    : fill(one ? text.page : text.pages, { count });
}

/** Documents still being read are re-checked every few seconds. */
export const PROCESSING_POLL_MS = 4000;

export function anyProcessing(documents: Document[]): boolean {
  return documents.some((d) => d.status === "uploaded");
}
