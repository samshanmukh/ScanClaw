import Reveal from "./Reveal";
import { Section } from "./Section";

const STACK = [
  { name: "NemoClaw", role: "Secure agent runtime and policy enforcement" },
  { name: "OpenClaw", role: "The always-on agent framework" },
  { name: "OpenShell", role: "Kernel-level sandbox with default-deny egress" },
  { name: "Hermes 3 70B", role: "Local model via Ollama — the judgment layer" },
  { name: "Dell GB10", role: "All inference runs on this device" },
];

export default function LocalFirst() {
  return (
    <Section
      id="local"
      eyebrow="Local-first by construction"
      title="Nothing leaves the box."
    >
      <div className="grid items-start gap-10 md:grid-cols-[1.4fr_1fr] md:gap-14">
        <div className="flex flex-col">
          {STACK.map((s, i) => (
            <Reveal key={s.name} delay={i * 70}>
              <div className="flex items-baseline justify-between gap-6 border-b border-line py-5">
                <span className="text-lg font-bold text-accent">{s.name}</span>
                <span className="text-right text-sm text-muted">{s.role}</span>
              </div>
            </Reveal>
          ))}
        </div>

        <Reveal delay={120}>
          <div className="card card-hover relative overflow-hidden p-8 shadow-[0_0_60px_-20px_rgba(37,227,137,0.4)]">
            <div className="text-xs uppercase tracking-widest text-faint">
              External calls
            </div>
            <div className="mt-4 text-8xl font-extrabold text-accent accent-glow">
              0
            </div>
            <div className="mt-5 h-px w-full bg-line" />
            <p className="mt-5 text-sm leading-relaxed text-muted">
              Every byte of inference happens on the GB10. Disconnect the network
              — it still runs.
            </p>
          </div>
        </Reveal>
      </div>
    </Section>
  );
}
