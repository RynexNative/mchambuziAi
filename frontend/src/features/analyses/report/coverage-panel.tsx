import {
  CheckCircle2,
  ChevronDown,
  CircleSlash,
  LockKeyhole,
  SlidersHorizontal,
} from "lucide-react";
import type { ReactNode } from "react";
import { Card, CardHeader } from "../../../components/ui/card";
import type { AppMessages } from "../../../i18n/messages/app-en";
import { useMessages } from "../../../i18n/use-language";
import { fill } from "../../../lib/format";

type Snapshot = Record<string, unknown>;

function object(value: unknown): Snapshot | null {
  return value && typeof value === "object" ? (value as Snapshot) : null;
}

interface Line {
  ok: boolean;
  text: ReactNode;
}

function externalLines(snapshot: Snapshot, text: AppMessages["coverage"]): Line[] {
  const result = object(snapshot.external_result);
  if (!result || result.status === "disabled") return [{ ok: false, text: text.externalOff }];
  if (result.status === "no_queries") return [{ ok: false, text: text.externalNoQueries }];
  const sources = object(result.sources) ?? {};
  const lines: Line[] = Object.entries(sources)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([name, raw]) => {
      const status = object(raw) ?? {};
      return status.error
        ? { ok: false, text: fill(text.sourceSkipped, { name }) }
        : {
            ok: true,
            text: fill(Number(status.records ?? 0) === 1 ? text.sourceWorksOne : text.sourceWorks, {
              name,
              count: Number(status.records ?? 0),
            }),
          };
    });
  if (result.queries_from === "title") lines.push({ ok: false, text: text.queriesFromTitle });
  return [{ ok: true, text: text.externalSources }, ...lines];
}

function aiLine(snapshot: Snapshot, text: AppMessages["coverage"]): Line | null {
  const settings = object(snapshot.verification);
  if (!settings) return null;
  const status = object(snapshot.verification_result)?.status;
  if (status === "unavailable") return { ok: false, text: text.aiUnavailable };
  if (status === "not_needed") return { ok: true, text: text.aiNotNeeded };
  return {
    ok: true,
    text: fill(text.aiDone, { model: `${settings.provider} / ${settings.model}` }),
  };
}

/** Names of the library categories an analysis was narrowed to; null for the whole library. */
function categoryNames(value: unknown): string | null {
  if (!Array.isArray(value) || value.length === 0) return null;
  return value.map((c) => String(object(c)?.name ?? "")).join(", ");
}

interface Setting {
  label: string;
  value: string;
  detail?: string;
}

/** The models and thresholds the analysis recorded in its snapshot (CLAUDE.md principle 5). */
function settingRows(snapshot: Snapshot, text: AppMessages["coverage"]): Setting[] {
  const rows: Setting[] = [];
  const exact = object(snapshot.exact);
  if (exact) {
    rows.push({
      label: text.settingExact,
      value: fill(text.settingExactValue, {
        size: String(exact.shingle_size),
        min: String(exact.min_match_words),
      }),
    });
  }
  const semantic = object(snapshot.semantic);
  if (semantic) {
    const revision = semantic.embedding_revision
      ? ` @ ${String(semantic.embedding_revision).slice(0, 8)}`
      : "";
    rows.push({
      label: text.settingMeaning,
      value: `${String(semantic.embedding_model)}${revision}`,
      detail: fill(text.settingThreshold, { threshold: String(semantic.candidate_threshold) }),
    });
  }
  const verification = object(snapshot.verification);
  if (verification) {
    rows.push({
      label: text.settingAi,
      value: `${String(verification.provider)} / ${String(verification.model)}`,
      detail: fill(text.settingPrompt, { prompt: String(verification.prompt_version) }),
    });
  }
  const summary = object(snapshot.summary);
  if (summary?.prompt_version) {
    rows.push({
      label: text.settingOverview,
      value: summary.model ? `${String(summary.provider)} / ${String(summary.model)}` : "—",
      detail: fill(text.settingPrompt, { prompt: String(summary.prompt_version) }),
    });
  }
  return rows;
}

/** "What was checked": built from the analysis's config_snapshot (CLAUDE.md principle 5). */
export function CoveragePanel({ snapshot }: { snapshot: Snapshot }) {
  const text = useMessages().app.coverage;
  const lines: Line[] = [];
  if (snapshot.repository_documents !== undefined) {
    lines.push({
      ok: true,
      text: fill(
        Number(snapshot.repository_documents) === 1 ? text.repositoryOne : text.repository,
        { count: Number(snapshot.repository_documents) },
      ),
    });
  }
  const narrowed = categoryNames(snapshot.library_categories);
  if (narrowed) lines.push({ ok: false, text: fill(text.narrowed, { names: narrowed }) });
  lines.push(...externalLines(snapshot, text));
  const ai = aiLine(snapshot, text);
  if (ai) lines.push(ai);
  const settings = settingRows(snapshot, text);

  return (
    <Card className="flex flex-col">
      <CardHeader title={text.title} />
      <ul className="flex flex-col gap-2 px-5 py-4 text-sm text-ink-800">
        {lines.map((line, index) => (
          <li key={index} className="flex gap-2">
            {line.ok ? (
              <CheckCircle2
                aria-hidden="true"
                className="mt-0.5 size-4 shrink-0 text-success-700"
              />
            ) : (
              <CircleSlash aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-ink-400" />
            )}
            <span>{line.text}</span>
          </li>
        ))}
      </ul>

      {/* A limit of the tool, kept apart from the list so it is not read as one more check. */}
      <div className="mx-5 mb-4 flex gap-3 rounded-xl bg-warning-50 px-3.5 py-3">
        <span className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-surface/70 text-warning-700">
          <LockKeyhole aria-hidden="true" className="size-3.5" />
        </span>
        <div className="min-w-0">
          <p className="text-xs font-semibold text-warning-700">{text.notCoveredTitle}</p>
          <p className="mt-0.5 text-xs leading-5 text-ink-600">{text.notCovered}</p>
        </div>
      </div>

      {settings.length > 0 && (
        <details className="group mt-auto border-t border-line">
          <summary className="flex cursor-pointer list-none items-center gap-2.5 px-5 py-3 text-sm font-semibold text-ink-800 transition-colors hover:bg-tint/50 hover:text-brand-700 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-brand-500 [&::-webkit-details-marker]:hidden">
            <span className="flex size-7 items-center justify-center rounded-lg bg-tint text-brand-600">
              <SlidersHorizontal aria-hidden="true" className="size-3.5" />
            </span>
            {text.settings}
            <ChevronDown
              aria-hidden="true"
              className="ml-auto size-4 text-ink-400 transition-transform duration-200 group-open:rotate-180 motion-reduce:transition-none"
            />
          </summary>
          <div className="px-5 pb-4">
            <p className="mb-3 text-xs text-ink-400">{text.settingsHint}</p>
            <dl className="divide-y divide-line overflow-hidden rounded-xl ring-1 ring-line">
              {settings.map((row) => (
                <div key={row.label} className="flex flex-col gap-0.5 bg-surface px-3.5 py-2.5">
                  <dt className="text-[11px] font-semibold text-ink-400">{row.label}</dt>
                  <dd className="text-xs leading-5 break-words text-ink-950">
                    {row.value}
                    {row.detail && (
                      <span className="ml-1.5 inline-block rounded-full bg-tint px-2 text-[11px] text-ink-600">
                        {row.detail}
                      </span>
                    )}
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </details>
      )}
    </Card>
  );
}
