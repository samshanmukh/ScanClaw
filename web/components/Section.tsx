import Reveal from "./Reveal";

export function Eyebrow({ children }: { children: React.ReactNode }) {
  return (
    <span className="pill inline-block px-4 py-1.5 text-[11px] uppercase">
      {children}
    </span>
  );
}

export function Section({
  id,
  eyebrow,
  title,
  intro,
  children,
  className = "",
}: {
  id?: string;
  eyebrow?: string;
  title?: React.ReactNode;
  intro?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section
      id={id}
      className={`relative mx-auto w-full max-w-6xl px-6 py-24 md:py-32 ${className}`}
    >
      {(eyebrow || title) && (
        <Reveal className="mb-12 md:mb-16">
          {eyebrow && <Eyebrow>{eyebrow}</Eyebrow>}
          {title && (
            <h2 className="mt-6 text-3xl font-bold tracking-tight text-fg md:text-5xl">
              {title}
            </h2>
          )}
          {intro && (
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-muted md:text-lg">
              {intro}
            </p>
          )}
        </Reveal>
      )}
      {children}
    </section>
  );
}
