import { useMessages } from "../../../i18n/use-language";
import { config } from "../../../lib/config";
import { sectionIds } from "../anchors";
import { DemoRequestForm } from "../demo/demo-request-form";

export function DemoSection() {
  const { demo } = useMessages();
  return (
    <section
      id={sectionIds.demo}
      className="flex scroll-mt-4 flex-col gap-8 rounded-[28px] bg-linear-to-r from-brand-700 via-brand-600 to-sky-500 px-6 py-12 sm:px-10 lg:flex-row lg:items-center lg:justify-between"
    >
      <div className="max-w-lg">
        <h2 className="font-display text-4xl leading-[0.95] text-white sm:text-5xl">
          {demo.title}
        </h2>
        <p className="mt-4 text-xs leading-relaxed text-white/80">{demo.body}</p>
      </div>
      {/* Without a contact address there is nowhere to send the request, so no form. */}
      {config.contactEmail && <DemoRequestForm />}
    </section>
  );
}
