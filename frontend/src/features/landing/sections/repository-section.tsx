import { Eyebrow } from "../../../components/ui/eyebrow";
import { useMessages } from "../../../i18n/use-language";
import { landingImages } from "../images";

export function RepositorySection() {
  const { repository } = useMessages();
  return (
    <section className="relative isolate overflow-hidden rounded-[28px] bg-ink-950">
      <img
        src={landingImages.thesisLibrary}
        alt=""
        loading="lazy"
        className="absolute inset-0 -z-10 size-full object-cover"
      />
      <div className="absolute inset-0 -z-10 bg-linear-to-t from-ink-950/95 via-ink-950/60 to-ink-950/10" />
      <div className="flex min-h-[360px] flex-col justify-end gap-6 px-6 py-8 sm:px-10 lg:flex-row lg:items-end lg:justify-between">
        <div className="max-w-xl">
          <Eyebrow className="text-brand-300">{repository.eyebrow}</Eyebrow>
          <h2 className="mt-3 font-display text-4xl leading-[0.95] text-white sm:text-5xl">
            {repository.title}
          </h2>
        </div>
        <p className="max-w-xs text-sm leading-relaxed text-white/80">{repository.body}</p>
      </div>
    </section>
  );
}
