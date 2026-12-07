import { CheckCircle2, FileText, LoaderCircle, TriangleAlert } from "lucide-react";
import { Badge } from "../../components/ui/badge";
import { useLanguage } from "../../i18n/use-language";
import type { Document, DocumentStatus } from "../../types/contracts";

export function DocumentStatusBadge({ status }: { status: DocumentStatus }) {
  const text = useLanguage().messages.app.documentStatus;
  if (status === "extracted") {
    return (
      <Badge tone="success" icon={<CheckCircle2 aria-hidden="true" className="size-3.5" />}>
        {text.extracted}
      </Badge>
    );
  }
  if (status === "failed") {
    return (
      <Badge tone="danger" icon={<TriangleAlert aria-hidden="true" className="size-3.5" />}>
        {text.failed}
      </Badge>
    );
  }
  return (
    <Badge
      tone="warning"
      icon={<LoaderCircle aria-hidden="true" className="size-3.5 animate-spin" />}
    >
      {text.uploaded}
    </Badge>
  );
}

export function FileTypeIcon({ document }: { document: Document }) {
  const isPdf = document.mime_type === "application/pdf";
  return (
    <span
      className={`flex size-9 shrink-0 items-center justify-center rounded-xl text-[10px] font-bold ${
        isPdf ? "bg-danger-50 text-danger-700" : "bg-tint text-brand-700"
      }`}
      aria-hidden="true"
    >
      {isPdf ? "PDF" : <FileText className="size-4" />}
    </span>
  );
}
