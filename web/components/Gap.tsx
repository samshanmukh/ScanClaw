import Reveal from "./Reveal";
import { Section } from "./Section";

const ROWS = [
  {
    name: "Cloud compliance tools",
    detail:
      "Legally barred for banks, hospitals, and defense — regulated data cannot leave the premises.",
    verdict: "Cannot be used",
    bad: true,
  },
  {
    name: "Manual review",
    detail:
      "Staff spot-check a small fraction of files. Slow, unscalable, error-prone by nature.",
    verdict: "Misses most exposures",
    bad: true,
  },
  {
    name: "Scanclaw",
    detail:
      "Automated and fully on-premises. Inspects every file as it arrives, without external calls.",
    verdict: "Automated + local",
    bad: false,
  },
];

export default function Gap() {
  return (
    <Section
      id="gap"
      eyebrow="The Gap"
      title="The organizations that need this most can't use the cloud."
    >
      <div className="flex flex-col gap-4">
        {ROWS.map((r, i) => (
          <Reveal key={r.name} delay={i * 90}>
            <div
              className={`card card-hover grid grid-cols-1 items-center gap-4 p-6 md:grid-cols-[1.1fr_2fr_auto] md:gap-8 md:p-7 ${
                r.bad ? "" : "border-accent/50 bg-accent/[0.04]"
              }`}
            >
              <div
                className={`text-xl font-bold ${
                  r.bad ? "text-fg" : "text-accent"
                }`}
              >
                {r.name}
              </div>
              <div className="text-sm leading-relaxed text-muted">{r.detail}</div>
              <div
                className={`justify-self-start text-sm font-semibold md:justify-self-end ${
                  r.bad ? "text-faint" : "text-accent"
                }`}
              >
                {r.verdict}
              </div>
            </div>
          </Reveal>
        ))}
      </div>
    </Section>
  );
}
