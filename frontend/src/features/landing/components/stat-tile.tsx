/** A short figure with a caption, on a soft tint. */
export function StatTile({ value, label }: { value: string; label: string }) {
  return (
    <div className="rounded-2xl bg-tint px-4 py-4">
      <p className="font-display text-3xl text-ink-950">{value}</p>
      <p className="mt-1 text-[11px] text-ink-600">{label}</p>
    </div>
  );
}
