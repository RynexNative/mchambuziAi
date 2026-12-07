import { documentsApi } from "../../api/endpoints";
import { ErrorState, LoadingState } from "../../components/feedback/states";
import { useResource } from "../../hooks/use-resource";
import { useMessages } from "../../i18n/use-language";
import { fill } from "../../lib/format";
import type { Section } from "../../types/contracts";
import { segmentText } from "./text-segments";

/**
 * The text the system read from the file. Parts left out of the score (references, title page,
 * table of contents...) are muted and labelled, so the reader can check they were recognised.
 */
export function ExtractedText({ documentId }: { documentId: string }) {
  const messages = useMessages().app;
  const content = useResource(`text:${documentId}`, async (signal) => {
    const [text, sections] = await Promise.all([
      documentsApi.text(documentId, { signal }),
      documentsApi.sections(documentId, { signal }),
    ]);
    return { text: text.text, sections };
  });

  if (content.error) return <ErrorState error={content.error} onRetry={content.reload} />;
  if (!content.data) return <LoadingState />;

  const excluded = content.data.sections
    .filter((section) => section.excluded)
    .map((section) => ({ start: section.start_char, end: section.end_char, value: section }));
  const segments = segmentText<Section>(content.data.text, excluded);

  return (
    <div className="max-h-[70vh] overflow-y-auto rounded-xl bg-canvas p-5 font-serif text-[15px] leading-7 whitespace-pre-wrap text-ink-800">
      {segments.map((segment) => {
        const section = segment.covering[0];
        if (!section) return <span key={segment.start}>{segment.text}</span>;
        const label = fill(messages.document.excludedPart, {
          kind: messages.sectionKinds[section.kind],
        });
        return (
          <span key={segment.start} className="text-ink-400" title={label}>
            {segment.start === section.start_char && (
              <span className="mr-1 inline-block rounded bg-tint px-1.5 font-sans text-[11px] font-semibold text-ink-600 not-italic">
                {label}
              </span>
            )}
            {segment.text}
          </span>
        );
      })}
    </div>
  );
}
