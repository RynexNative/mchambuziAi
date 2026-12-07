import { CheckCircle2, Clock, LoaderCircle, TriangleAlert } from "lucide-react";
import { Badge } from "../../components/ui/badge";
import { useMessages } from "../../i18n/use-language";
import type { AnalysisStatus } from "../../types/contracts";

export function AnalysisStatusBadge({ status }: { status: AnalysisStatus }) {
  const text = useMessages().app.analysisStatus;
  const icon = "size-3.5";
  switch (status) {
    case "completed":
      return (
        <Badge tone="success" icon={<CheckCircle2 aria-hidden="true" className={icon} />}>
          {text.completed}
        </Badge>
      );
    case "failed":
      return (
        <Badge tone="danger" icon={<TriangleAlert aria-hidden="true" className={icon} />}>
          {text.failed}
        </Badge>
      );
    case "running":
      return (
        <Badge
          tone="brand"
          icon={<LoaderCircle aria-hidden="true" className={`${icon} animate-spin`} />}
        >
          {text.running}
        </Badge>
      );
    case "queued":
      return (
        <Badge tone="warning" icon={<Clock aria-hidden="true" className={icon} />}>
          {text.queued}
        </Badge>
      );
  }
}
