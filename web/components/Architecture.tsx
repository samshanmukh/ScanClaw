import Reveal from "./Reveal";
import { Section } from "./Section";

const AGENTS = [
  {
    n: "01",
    name: "Watcher",
    desc: "Detects a new file the moment it appears",
    icon: (
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7z M12 9a3 3 0 100 6 3 3 0 000-6z" />
    ),
  },
  {
    n: "02",
    name: "Reader",
    desc: "Opens it and reads every cell",
    icon: <path d="M4 4h12l4 4v12H4z M14 4v4h4 M7 12h8 M7 16h8" />,
  },
  {
    n: "03",
    name: "Verdict",
    desc: "Regex and a local model judge the content",
    icon: <path d="M12 3v18 M5 7l-2 6h6l-2-6 M19 7l-2 6h6l-2-6 M4 21h16" />,
  },
  {
    n: "04",
    name: "Enforcer",
    desc: "Returns it clean, or quarantines it",
    icon: <path d="M12 2.5l8 4v5c0 4.6-3.2 8.4-8 9.5-4.8-1.1-8-4.9-8-9.5v-5l8-4z M8.5 12l2.2 2.2 4.8-4.8" />,
  },
];

export default function Architecture() {
  return (
    <Section id="architecture" eyebrow="Architecture" title="Four cooperating agents.">
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {AGENTS.map((a, i) => (
          <Reveal key={a.name} delay={i * 90}>
            <div className="card card-hover h-full p-7">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-accent">{a.n}</span>
                <svg
                  width="22"
                  height="22"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="#25e389"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="opacity-80"
                >
                  {a.icon}
                </svg>
              </div>
              <div className="mt-5 text-xl font-bold">{a.name}</div>
              <p className="mt-3 text-sm leading-relaxed text-muted">{a.desc}</p>
            </div>
          </Reveal>
        ))}
      </div>

      <Reveal delay={120}>
        <div className="card mt-6 flex items-start gap-3 border-accent/40 bg-accent/[0.04] p-6">
          <span className="mt-0.5 text-accent">🔒</span>
          <p className="text-sm leading-relaxed text-muted">
            <span className="font-semibold text-accent">Privacy by design.</span>{" "}
            The verdict carries only the violation type and location — never the
            raw value it found.
          </p>
        </div>
      </Reveal>
    </Section>
  );
}
