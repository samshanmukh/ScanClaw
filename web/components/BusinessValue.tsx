import Reveal from "./Reveal";
import { Section } from "./Section";

const POINTS = [
  {
    title: "Who buys",
    body: "Banks, hospitals, law firms, defense — regulated industries with dedicated compliance budgets.",
  },
  {
    title: "Why it's required",
    body: "Compliance is a legal obligation, not discretionary spend. Failure means fines and lost licenses.",
  },
  {
    title: "Why Scanclaw",
    body: "The only option that's automated AND runs on the customer's own hardware. Cloud rivals are disqualified.",
  },
];

export default function BusinessValue() {
  return (
    <Section
      id="business"
      eyebrow="Business Value"
      title="A mandated purchase, with one viable vendor."
    >
      <div className="grid items-center gap-10 md:grid-cols-[1.4fr_1fr] md:gap-14">
        <div className="flex flex-col">
          {POINTS.map((p, i) => (
            <Reveal key={p.title} delay={i * 80}>
              <div className="border-b border-line py-6">
                <div className="text-lg font-bold text-accent">{p.title}</div>
                <p className="mt-2 text-sm leading-relaxed text-muted">{p.body}</p>
              </div>
            </Reveal>
          ))}
        </div>

        <Reveal delay={120}>
          <div className="card card-hover p-8 shadow-[0_0_60px_-20px_rgba(37,227,137,0.4)]">
            <div className="text-xs uppercase tracking-widest text-faint">
              Return on investment
            </div>
            <div className="mt-4 text-6xl font-extrabold text-accent accent-glow md:text-7xl">
              One
            </div>
            <div className="mt-3 text-lg font-semibold">prevented leak</div>
            <div className="mt-5 h-px w-full bg-line" />
            <p className="mt-5 text-sm text-muted">
              pays for the entire deployment.
            </p>
          </div>
        </Reveal>
      </div>
    </Section>
  );
}
