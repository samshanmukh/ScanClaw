import Reveal from "./Reveal";

const STATS = [
  { value: "~10s", label: "File to verdict" },
  { value: "0", label: "Cloud calls" },
  { value: "On-device", label: "Hermes 3 · GB10" },
];

export default function Hero() {
  return (
    <section id="top" className="relative overflow-hidden pt-32 md:pt-40">
      <div className="glow-bg" />
      <div className="grid-bg" />

      <div className="relative mx-auto max-w-5xl px-6 text-center">
        <Reveal>
          <span className="pill inline-block px-5 py-2 text-[11px] uppercase">
            Dell × NVIDIA Hackathon
          </span>
        </Reveal>

        <Reveal delay={80}>
          <h1 className="mt-8 text-6xl font-extrabold tracking-tight text-accent accent-glow md:text-8xl">
            Scanclaw
          </h1>
        </Reveal>

        <Reveal delay={140}>
          <p className="mt-5 text-2xl font-medium text-muted md:text-3xl">
            Local AI Compliance Gatekeeper
          </p>
        </Reveal>

        <Reveal delay={200}>
          <p className="mx-auto mt-7 max-w-2xl text-base leading-relaxed text-muted md:text-lg">
            An always-on AI agent that inspects every file the instant it lands —
            detecting exposed sensitive data{" "}
            <span className="text-fg">entirely on-device</span>, with{" "}
            <span className="text-fg">zero cloud dependency</span>.
          </p>
        </Reveal>

        <Reveal delay={260}>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <a
              href="#demo"
              className="rounded-full bg-accent px-6 py-3 text-sm font-semibold text-ink transition-transform hover:scale-[1.03]"
            >
              See it catch a file →
            </a>
            <a
              href="#architecture"
              className="rounded-full border border-line px-6 py-3 text-sm font-semibold text-fg transition-colors hover:border-accent/50"
            >
              How it works
            </a>
          </div>
        </Reveal>

        <Reveal delay={340}>
          <div className="card mx-auto mt-16 grid max-w-3xl grid-cols-1 divide-y divide-line sm:grid-cols-3 sm:divide-x sm:divide-y-0">
            {STATS.map((s) => (
              <div key={s.label} className="px-6 py-7 text-center">
                <div className="text-3xl font-bold text-accent md:text-4xl">
                  {s.value}
                </div>
                <div className="mt-2 text-xs uppercase tracking-widest text-faint">
                  {s.label}
                </div>
              </div>
            ))}
          </div>
        </Reveal>
      </div>
    </section>
  );
}
