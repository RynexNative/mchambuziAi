import { CircleDashed, FileText, LoaderCircle, ScanSearch, Upload } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { activityApi, documentsApi } from "../../api/endpoints";
import { ErrorState, LoadingState } from "../../components/feedback/states";
import { useToast } from "../../components/feedback/toast-context";
import { MonthChart } from "../../components/stats/month-chart";
import { Tile } from "../../components/stats/stat-tile";
import { Button } from "../../components/ui/button";
import { Card, CardHeader } from "../../components/ui/card";
import { PageHeader } from "../../components/ui/page-header";
import { useResource } from "../../hooks/use-resource";
import { useLanguage } from "../../i18n/use-language";
import { fill, formatNumber } from "../../lib/format";
import { routes } from "../../lib/routes";
import { ANALYSIS_POLL_MS } from "../analyses/analysis-stages";
import { isInstitutionAdmin } from "../auth/roles";
import { useMe } from "../auth/use-auth";
import { UploadDialog } from "../documents/upload-dialog";
import { RecentReports, RunningAnalyses, WaitingDocuments, Welcome } from "./dashboard-sections";
import { InstitutionSection } from "./institution-section";

const MONTHS = 6;
/** Refresh while something runs, so progress moves and finished reports appear. */
const RUNNING_POLL_MS = ANALYSIS_POLL_MS * 2;

/**
 * Home of lecturers and admins. Lecturers see their own work; admins see their institution
 * first (what used to be the Overview page), then their own work.
 */
export function DashboardPage() {
  const me = useMe();
  const { messages, language } = useLanguage();
  const text = messages.app.dashboard;
  const navigate = useNavigate();
  const admin = isInstitutionAdmin(me);
  const toast = useToast();
  const [uploading, setUploading] = useState(false);
  const dashboard = useResource(
    "dashboard",
    (signal) => activityApi.dashboard(MONTHS, { signal }),
    { pollEvery: (data) => (data.in_progress.length > 0 ? RUNNING_POLL_MS : null) },
  );

  const header = (
    <PageHeader
      title={me.full_name ? fill(text.greeting, { name: me.full_name }) : text.title}
      lead={admin ? text.leadAdmin : text.lead}
      actions={
        <Button size="md" onClick={() => setUploading(true)}>
          <Upload aria-hidden="true" className="size-4" />
          {messages.app.documents.upload}
        </Button>
      }
    />
  );
  const uploadDialog = uploading && (
    <UploadDialog
      upload={documentsApi.upload}
      onClose={() => setUploading(false)}
      onUploaded={(document) => {
        toast(messages.app.upload.done);
        navigate(routes.document(document.id));
      }}
    />
  );

  if (dashboard.error) return <ErrorState error={dashboard.error} onRetry={dashboard.reload} />;
  if (!dashboard.data) return <LoadingState />;
  const { totals, in_progress, recent, not_analysed, months } = dashboard.data;
  const n = (value: number) => formatNumber(value, language);

  const myWork = (
    <>
      {in_progress.length > 0 && (
        <div className="mb-6">
          <RunningAnalyses items={in_progress} />
        </div>
      )}
      <RecentReports items={recent} />
      {not_analysed.length > 0 && (
        <div className="mt-6">
          <WaitingDocuments items={not_analysed} />
        </div>
      )}
    </>
  );

  if (admin) {
    return (
      <>
        {header}
        <InstitutionSection name={me.institution_name} />
        <section aria-labelledby="my-work-heading" className="mt-12">
          <h2 id="my-work-heading" className="mb-4 font-display text-3xl text-ink-950">
            {text.mine}
          </h2>
          {myWork}
        </section>
        {uploadDialog}
      </>
    );
  }

  if (totals.documents === 0) {
    return (
      <>
        {header}
        <Welcome onUpload={() => setUploading(true)} />
        {uploadDialog}
      </>
    );
  }

  return (
    <>
      {header}
      <div className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
        <Tile icon={FileText} label={text.totals.documents} value={n(totals.documents)} />
        <Tile icon={ScanSearch} label={text.totals.analyses} value={n(totals.analyses)} />
        <Tile icon={LoaderCircle} label={text.totals.inProgress} value={n(totals.in_progress)} />
        <Tile icon={CircleDashed} label={text.totals.notAnalysed} value={n(totals.not_analysed)} />
      </div>

      <div className="mt-6">{myWork}</div>

      <Card className="mt-6">
        <CardHeader title={fill(text.activity, { count: MONTHS })} />
        <MonthChart months={months} />
      </Card>
      {uploadDialog}
    </>
  );
}
