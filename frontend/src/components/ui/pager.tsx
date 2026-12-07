import { useMessages } from "../../i18n/use-language";
import { fill } from "../../lib/format";
import { Button } from "./button";

/**
 * Previous / Next. With `total` it also says "1–25 of 80"; without it (lists the API does not
 * count), a short page means there is no next page.
 */
export function Pager({
  offset,
  limit,
  count,
  total,
  onChange,
}: {
  offset: number;
  limit: number;
  count: number;
  total?: number;
  onChange: (offset: number) => void;
}) {
  const text = useMessages().app;
  const hasNext = total === undefined ? count === limit : offset + count < total;
  if (offset === 0 && !hasNext) return null;
  return (
    <div className="flex items-center justify-between gap-3 px-5 py-3 text-sm text-ink-400">
      <span>
        {total !== undefined && count > 0
          ? fill(text.states.pageOf, { from: offset + 1, to: offset + count, total })
          : ""}
      </span>
      <div className="flex gap-2">
        <Button
          variant="outline"
          size="xs"
          disabled={offset === 0}
          onClick={() => onChange(Math.max(0, offset - limit))}
        >
          {text.actions.previous}
        </Button>
        <Button
          variant="outline"
          size="xs"
          disabled={!hasNext}
          onClick={() => onChange(offset + limit)}
        >
          {text.actions.next}
        </Button>
      </div>
    </div>
  );
}
