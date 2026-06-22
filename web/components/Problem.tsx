import Reveal from "./Reveal";
import { Section } from "./Section";

export default function Problem() {
  return (
    <Section id="problem" eyebrow="The Problem">
      <div className="grid items-center gap-10 md:grid-cols-2 md:gap-16">
        <Reveal>
          <h2 className="text-3xl font-bold tracking-tight md:text-5xl">
            Sensitive data quietly lands where it shouldn&apos;t.
          </h2>
          <p className="mt-7 text-lg leading-relaxed text-fg">
            A spreadsheet of Social Security numbers dropped into a shared folder.
            A payroll export saved to the wrong drive.
          </p>
          <p className="mt-4 text-lg leading-relaxed text-muted">
            No one reviews every file as it arrives — so the exposure sits
            undiscovered until an audit or a breach.
          </p>
        </Reveal>

        <Reveal delay={120}>
          <div className="card card-hover relative overflow-hidden p-8">
            <div className="text-xs uppercase tracking-widest text-faint">
              Maximum penalty
            </div>
            <div className="mt-4 text-7xl font-extrabold text-accent accent-glow md:text-8xl">
              4%
            </div>
            <div className="mt-3 text-lg font-semibold">of global annual revenue</div>
            <div className="mt-5 h-px w-full bg-line" />
            <p className="mt-5 text-sm text-muted">
              The ceiling for a single GDPR violation.
            </p>
          </div>
        </Reveal>
      </div>
    </Section>
  );
}
