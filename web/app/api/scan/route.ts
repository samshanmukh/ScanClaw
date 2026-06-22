import { scan, type Verdict } from "@/lib/scan";

// Pure in-process detection — no child processes, no filesystem, no Python.
// Runs anywhere (including Vercel serverless / edge-style hosts).
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const MAX_INPUT = 200_000; // chars

export async function POST(req: Request) {
  let body: { text?: string; filename?: string; useLlm?: boolean };
  try {
    body = await req.json();
  } catch {
    return json(err("invalid JSON"), 400);
  }

  const text = (body.text ?? "").slice(0, MAX_INPUT);
  if (!text.trim()) return json(err("empty input"), 400);

  const filename = (body.filename ?? "input.txt").slice(0, 256);

  try {
    const verdict = scan(text, filename);
    if (body.useLlm) {
      verdict.model_note =
        "local model runs in the scanclaw CLI; the hosted demo uses the deterministic engine";
    }
    // exit-code parity with the CLI is irrelevant here; always 200 with a verdict
    return json(verdict, 200);
  } catch (e) {
    return json(err(e instanceof Error ? e.message : String(e)), 500);
  }
}

function err(message: string): Verdict {
  return {
    ok: false,
    decision: "error",
    filetype: "",
    scanned_segments: 0,
    model_used: false,
    model_note: "",
    duration_ms: 0,
    findings: [],
    error: message,
  };
}

function json(v: Verdict, status: number) {
  return new Response(JSON.stringify(v), {
    status,
    headers: { "content-type": "application/json" },
  });
}
