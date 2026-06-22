import Reveal from "./Reveal";
import { Section } from "./Section";

const STAGES = [
  { tag: "Today", text: "Gatekeeps a watched folder" },
  { tag: "Next", text: "Sits at the file-system layer" },
  { tag: "Then", text: "Email and upload gateways" },
  { tag: "Vision", text: "Full on-device DLP enforcement" },
];

export default function Roadmap() {
  return (
    <Section
      id="roadmap"
      eyebrow="Roadmap"
      title="Today a folder. Tomorrow the perimeter."
    >
      <div className="grid gap-4 md:grid-cols-4">
        {STAGES.map((s, i) => (
          <Reveal key={s.tag} delay={i * 90}>
            <div className="card card-hover h-full p-7">
              <div className="text-xs font-semibold uppercase tracking-widest text-accent">
                {s.tag}
              </div>
              <p className="mt-4 text-lg font-semibold leading-snug">{s.text}</p>
            </div>
          </Reveal>
        ))}
      </div>

      <Reveal delay={140}>
        <h3 className="mt-20 text-4xl font-extrabold tracking-tight text-accent accent-glow md:text-6xl">
          Your data never leaves the room.
        </h3>
      </Reveal>
    </Section>
  );
}
