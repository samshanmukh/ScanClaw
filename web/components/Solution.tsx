import Reveal from "./Reveal";
import { Section } from "./Section";

const STATS = [
  { value: "1 drop", label: "User action" },
  { value: "1 verdict", label: "Agent decision" },
  { value: "0 bytes", label: "Leave the box" },
];

function Arrow() {
  return (
    <div className="flex items-center justify-center text-accent">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" className="rotate-90 md:rotate-0">
        <path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
}

export default function Solution() {
  return (
    <Section
      id="solution"
      eyebrow="The Solution"
      title="An always-on agent that guards the door."
      intro="Scanclaw inspects sensitive data the instant it appears and acts on it — entirely on-device, nothing leaves the machine."
    >
      <Reveal>
        <div className="grid items-stretch gap-3 md:grid-cols-[1fr_auto_1fr_auto_1.2fr]">
          <div className="card p-7">
            <div className="text-lg font-bold">Drop</div>
            <p className="mt-3 text-sm text-muted">A file lands in the watched folder</p>
          </div>
          <Arrow />
          <div className="card p-7">
            <div className="text-lg font-bold">Inspect</div>
            <p className="mt-3 text-sm text-muted">The agent reads and scans it</p>
          </div>
          <Arrow />
          <div className="flex flex-col gap-3">
            <div className="card flex items-center gap-3 border-accent/50 bg-accent/[0.05] p-5">
              <span className="text-sm font-bold text-accent">Clean</span>
              <span className="text-sm text-muted">returned to the user</span>
            </div>
            <div className="card flex items-center gap-3 border-danger/50 bg-danger/[0.05] p-5">
              <span className="text-sm font-bold text-danger">Violation</span>
              <span className="text-sm text-muted">quarantined</span>
            </div>
          </div>
        </div>
      </Reveal>

      <Reveal delay={120}>
        <div className="card mt-8 grid grid-cols-1 divide-y divide-line sm:grid-cols-3 sm:divide-x sm:divide-y-0">
          {STATS.map((s) => (
            <div key={s.label} className="px-6 py-7 text-center">
              <div className="text-3xl font-bold text-accent md:text-4xl">{s.value}</div>
              <div className="mt-2 text-xs uppercase tracking-widest text-faint">{s.label}</div>
            </div>
          ))}
        </div>
      </Reveal>
    </Section>
  );
}
