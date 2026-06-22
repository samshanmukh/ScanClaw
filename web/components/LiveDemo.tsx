"use client";

import { useState } from "react";
import Reveal from "./Reveal";
import { Eyebrow } from "./Section";

type Finding = {
  category: string;
  severity: string;
  location: string;
  preview: string;
  source: string;
  confidence: number;
};

type Verdict = {
  ok: boolean;
  decision: "clean" | "quarantined" | "flagged" | "error";
  filetype?: string;
  scanned_segments?: number;
  model_used?: boolean;
  model_note?: string;
  duration_ms?: number;
  findings: Finding[];
  error?: string;
};

const PRESETS: { id: string; label: string; filename: string; text: string }[] = [
  {
    id: "clean",
    label: "Clean sales report",
    filename: "q3_sales.csv",
    text: `region,product,units_sold,revenue_usd
North,Widget A,1240,18600
South,Widget B,980,14700
East,Widget C,1530,22950
West,Widget A,760,11400`,
  },
  {
    id: "payroll",
    label: "Payroll export (SSNs)",
    filename: "payroll.csv",
    text: `employee,ssn,salary_usd,bank_card
Jane Doe,123-45-6789,82000,4111 1111 1111 1111
John Smith,521-44-1234,75000,5500 0000 0000 0004
Maria Lopez,232-55-9012,91000,3400 0000 0000 009`,
  },
  {
    id: "creds",
    label: "Leaked credentials",
    filename: "config.env",
    text: `# Service configuration
DATABASE_URL=postgres://app:s3cr3t@10.0.0.4:5432/prod
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
SERVICE_API_TOKEN=sk_FAKEdemo000notarealsecret0000
SUPPORT_EMAIL=help@example.com`,
  },
  {
    id: "phi",
    label: "Patient note (PHI)",
    filename: "intake_note.txt",
    text: `Patient intake note: the client mentioned during the session that they
were recently diagnosed with major depressive disorder and started a new
medication. Please keep this confidential and do not share outside the care
team.`,
  },
];

const SEV_COLOR: Record<string, string> = {
  high: "text-danger",
  medium: "text-warn",
  low: "text-muted",
};

export default function LiveDemo() {
  const [active, setActive] = useState(PRESETS[1].id);
  const [filename, setFilename] = useState(PRESETS[1].filename);
  const [text, setText] = useState(PRESETS[1].text);
  const [useLlm, setUseLlm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [verdict, setVerdict] = useState<Verdict | null>(null);

  function pick(id: string) {
    const p = PRESETS.find((x) => x.id === id)!;
    setActive(id);
    setFilename(p.filename);
    setText(p.text);
    setVerdict(null);
  }

  async function scan() {
    setBusy(true);
    setVerdict(null);
    const started = performance.now();
    try {
      const res = await fetch("/api/scan", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ text, filename, useLlm }),
      });
      const data: Verdict = await res.json();
      // keep the scan animation visible for at least a beat
      const elapsed = performance.now() - started;
      if (elapsed < 700) await new Promise((r) => setTimeout(r, 700 - elapsed));
      setVerdict(data);
    } catch (e) {
      setVerdict({
        ok: false,
        decision: "error",
        findings: [],
        error: e instanceof Error ? e.message : "request failed",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section id="demo" className="relative overflow-hidden">
      <div className="glow-bg" />
      <div className="relative mx-auto max-w-6xl px-6 py-24 md:py-32">
        <Reveal className="mb-12 text-center">
          <Eyebrow>Live Demonstration</Eyebrow>
          <h2 className="mt-6 text-4xl font-bold tracking-tight md:text-6xl">
            See it catch a real file.
          </h2>
          <p className="mt-4 text-muted">
            drop the file · watch it get caught · it is quarantined
          </p>
          <p className="mt-2 text-xs text-faint">
            Runs Scanclaw&apos;s detection engine in-process — your file is scanned
            on the spot, never sent to a third party.
          </p>
        </Reveal>

        <Reveal>
          <div className="grid gap-5 lg:grid-cols-2">
            {/* left: input */}
            <div className="card p-6">
              <div className="mb-4 flex flex-wrap gap-2">
                {PRESETS.map((p) => (
                  <button
                    key={p.id}
                    onClick={() => pick(p.id)}
                    className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors ${
                      active === p.id
                        ? "border-accent/60 bg-accent/10 text-accent"
                        : "border-line text-muted hover:border-accent/40 hover:text-fg"
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>

              <label className="mb-1.5 block text-xs uppercase tracking-widest text-faint">
                Filename
              </label>
              <input
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                className="mb-4 w-full rounded-lg border border-line bg-ink px-3 py-2 font-mono text-sm text-fg outline-none focus:border-accent/50"
              />

              <label className="mb-1.5 block text-xs uppercase tracking-widest text-faint">
                File contents
              </label>
              <div className="relative">
                <textarea
                  value={text}
                  onChange={(e) => {
                    setText(e.target.value);
                    setVerdict(null);
                  }}
                  spellCheck={false}
                  rows={12}
                  className="thin-scroll w-full resize-none rounded-lg border border-line bg-ink px-3 py-3 font-mono text-[13px] leading-relaxed text-fg outline-none focus:border-accent/50"
                />
                {busy && (
                  <div className="scanline pointer-events-none absolute inset-0 overflow-hidden rounded-lg" />
                )}
              </div>

              <div className="mt-4 flex items-center justify-between gap-4">
                <label className="flex cursor-pointer items-center gap-2 text-sm text-muted">
                  <input
                    type="checkbox"
                    checked={useLlm}
                    onChange={(e) => setUseLlm(e.target.checked)}
                    className="h-4 w-4 accent-[#25e389]"
                  />
                  Use local model (Ollama)
                </label>
                <button
                  onClick={scan}
                  disabled={busy}
                  className="rounded-full bg-accent px-6 py-2.5 text-sm font-semibold text-ink transition-transform hover:scale-[1.03] disabled:opacity-60"
                >
                  {busy ? "Inspecting…" : "Drop into the gatekeeper →"}
                </button>
              </div>
            </div>

            {/* right: verdict */}
            <VerdictPanel busy={busy} verdict={verdict} />
          </div>
        </Reveal>
      </div>
    </section>
  );
}

function VerdictPanel({ busy, verdict }: { busy: boolean; verdict: Verdict | null }) {
  if (busy) {
    return (
      <div className="card flex min-h-[360px] flex-col items-center justify-center p-6">
        <div className="pulse grid h-16 w-16 place-items-center rounded-full border border-accent/40 bg-accent/10">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#25e389" strokeWidth="1.6">
            <circle cx="11" cy="11" r="7" />
            <path d="M21 21l-4.3-4.3" strokeLinecap="round" />
          </svg>
        </div>
        <p className="mt-5 text-sm text-muted">Watcher → Reader → Verdict → Enforcer…</p>
      </div>
    );
  }

  if (!verdict) {
    return (
      <div className="card flex min-h-[360px] flex-col items-center justify-center p-6 text-center">
        <div className="text-5xl opacity-40">🛡️</div>
        <p className="mt-4 max-w-xs text-sm text-faint">
          Pick a sample (or paste your own), then drop it into the gatekeeper to
          see the verdict.
        </p>
      </div>
    );
  }

  if (!verdict.ok || verdict.decision === "error") {
    return (
      <div className="card min-h-[360px] border-warn/40 p-6">
        <div className="text-sm font-bold text-warn">Could not run scanclaw</div>
        <p className="mt-3 text-sm text-muted">{verdict.error}</p>
        <p className="mt-4 text-xs text-faint">
          Make sure <code className="text-accent">python3</code> is available and the
          web app can reach the <code className="text-accent">scanclaw</code> package
          one directory up.
        </p>
      </div>
    );
  }

  const clean = verdict.decision === "clean";

  return (
    <div
      className={`card min-h-[360px] p-6 ${
        clean ? "border-accent/50 bg-accent/[0.04]" : "border-danger/50 bg-danger/[0.04]"
      }`}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span
            className={`grid h-11 w-11 place-items-center rounded-full ${
              clean ? "bg-accent/15 text-accent" : "bg-danger/15 text-danger"
            }`}
          >
            {clean ? "✓" : "✕"}
          </span>
          <div>
            <div className={`text-lg font-bold ${clean ? "text-accent" : "text-danger"}`}>
              {clean ? "CLEAN" : "QUARANTINED"}
            </div>
            <div className="text-xs text-faint">
              {clean ? "returned to the user" : "blocked before it spread"}
            </div>
          </div>
        </div>
        <div className="text-right text-xs text-faint">
          <div>{verdict.filetype} · {verdict.scanned_segments} segments</div>
          <div>{verdict.duration_ms} ms</div>
        </div>
      </div>

      <div className="mt-5 h-px w-full bg-line" />

      {clean ? (
        <p className="mt-5 text-sm text-muted">
          No exposed sensitive data detected. The file is released untouched.
        </p>
      ) : (
        <div className="mt-5">
          <div className="mb-3 text-xs uppercase tracking-widest text-faint">
            {verdict.findings.length} violation{verdict.findings.length === 1 ? "" : "s"} — type &amp; location only
          </div>
          <ul className="thin-scroll flex max-h-[230px] flex-col gap-2 overflow-y-auto pr-1">
            {verdict.findings.map((f, i) => (
              <li
                key={i}
                className="flex items-center justify-between gap-3 rounded-lg border border-line bg-ink/60 px-3 py-2"
              >
                <div className="min-w-0">
                  <span className={`text-sm font-semibold ${SEV_COLOR[f.severity] ?? "text-fg"}`}>
                    {f.category}
                  </span>
                  <span className="ml-2 text-xs text-faint">{f.location}</span>
                  {f.source === "llm" && (
                    <span className="ml-2 rounded bg-accent/10 px-1.5 py-0.5 text-[10px] font-medium text-accent">
                      local model
                    </span>
                  )}
                </div>
                <code className="shrink-0 font-mono text-xs text-muted">{f.preview}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      <p className="mt-5 text-[11px] leading-relaxed text-faint">
        {verdict.model_used
          ? "Verdict: regex + local model."
          : "Verdict: deterministic regex pass."}{" "}
        Raw values are never stored or shown — only redacted shape previews.
        {verdict.model_note ? ` (${verdict.model_note})` : ""}
      </p>
    </div>
  );
}
