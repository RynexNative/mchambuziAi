import { CheckCircle2, CircleSlash, ShieldAlert } from "lucide-react";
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

/** "What was checked": built from the analysis's config_snapshot (CLAUDE.md principle 5). */
export function CoveragePanel({ snapshot }: { snapshot: Snapshot }) {
  const text = useMessages().app.coverage;
  const exact = object(snapshot.exact);
  const semantic = object(snapshot.semantic);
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
  lines.push(...externalLines(snapshot, text));
  const ai = aiLine(snapshot, text);
  if (ai) lines.push(ai);

  return (
    <Card>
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
        <li className="flex gap-2 text-ink-600">
          <ShieldAlert aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-warning-700" />
          {text.notCovered}
        </li>
      </ul>
      {(exact || semantic) && (
        <details className="border-t border-line px-5 py-3 text-xs text-ink-400">
          <summary className="cursor-pointer font-semibold text-ink-600">{text.settings}</summary>
          <ul className="mt-2 flex flex-col gap-1">
            {exact && (
              <li>
                {fill(text.exactSettings, {
                  size: String(exact.shingle_size),
                  min: String(exact.min_match_words),
                })}
              </li>
            )}
            {semantic && (
              <li>
                {fill(text.semanticSettings, {
                  model: `${semantic.embedding_model}${semantic.embedding_revision ? ` @ ${String(semantic.embedding_revision).slice(0, 8)}` : ""}`,
                  threshold: String(semantic.candidate_threshold),
                })}
              </li>
            )}
          </ul>
        </details>
      )}
    </Card>
  );
}
