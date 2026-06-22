import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

// Repo root holds the `scanclaw` Python package. The web app runs from web/,
// so the package lives one level up (overridable for other deployments).
const REPO_ROOT = process.env.SCANCLAW_REPO || path.resolve(process.cwd(), "..");

const MAX_INPUT = 200_000; // chars — plenty for a demo, bounds abuse
const SAFE_EXT = /^[a-z0-9]{1,8}$/i;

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

function run(
  cmd: string,
  args: string[],
  cwd: string,
  env: NodeJS.ProcessEnv
): Promise<{ code: number; stdout: string; stderr: string }> {
  return new Promise((resolve) => {
    const child = spawn(cmd, args, { cwd, env });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (d) => (stdout += d.toString()));
    child.stderr.on("data", (d) => (stderr += d.toString()));
    child.on("error", (e) => resolve({ code: 127, stdout, stderr: String(e) }));
    child.on("close", (code) => resolve({ code: code ?? 1, stdout, stderr }));
    // hard timeout safety net
    setTimeout(() => child.kill("SIGKILL"), 90_000);
  });
}

export async function POST(req: Request) {
  let body: { text?: string; filename?: string; useLlm?: boolean };
  try {
    body = await req.json();
  } catch {
    return json({ ok: false, decision: "error", findings: [], error: "invalid JSON" }, 400);
  }

  const text = (body.text ?? "").slice(0, MAX_INPUT);
  if (!text.trim()) {
    return json({ ok: false, decision: "error", findings: [], error: "empty input" }, 400);
  }

  const rawExt = (body.filename?.split(".").pop() ?? "txt").toLowerCase();
  const ext = SAFE_EXT.test(rawExt) ? rawExt : "txt";

  let dir = "";
  try {
    dir = await mkdtemp(path.join(tmpdir(), "scanclaw-web-"));
    const file = path.join(dir, `${randomUUID()}.${ext}`);
    await writeFile(file, text, "utf8");

    const env: NodeJS.ProcessEnv = {
      ...process.env,
      PYTHONPATH: `${REPO_ROOT}${process.env.PYTHONPATH ? `:${process.env.PYTHONPATH}` : ""}`,
      // Keep the demo isolated from the user's real ~/.scanclaw.
      SCANCLAW_HOME: dir,
    };

    const args = ["-m", "scanclaw", "scan", file, "--report-only", "--json"];
    if (!body.useLlm) args.push("--no-llm");

    const { code, stdout, stderr } = await run("python3", args, REPO_ROOT, env);

    // scanclaw exits 0 (clean) or 2 (violations); both carry JSON on stdout.
    if (code !== 0 && code !== 2) {
      return json(
        { ok: false, decision: "error", findings: [], error: stderr.trim() || `scanclaw exited ${code}` },
        500
      );
    }

    const records = JSON.parse(stdout) as Array<{
      decision: Verdict["decision"];
      filetype: string;
      scanned_segments: number;
      model_used: boolean;
      model_note: string;
      duration_ms: number;
      findings: Finding[];
    }>;
    const rec = records[0];
    if (!rec) {
      return json({ ok: false, decision: "error", findings: [], error: "no verdict produced" }, 500);
    }

    const verdict: Verdict = {
      ok: true,
      decision: rec.decision,
      filetype: rec.filetype,
      scanned_segments: rec.scanned_segments,
      model_used: rec.model_used,
      model_note: rec.model_note,
      duration_ms: rec.duration_ms,
      findings: rec.findings ?? [],
    };
    return json(verdict, 200);
  } catch (e) {
    return json(
      { ok: false, decision: "error", findings: [], error: e instanceof Error ? e.message : String(e) },
      500
    );
  } finally {
    if (dir) await rm(dir, { recursive: true, force: true }).catch(() => {});
  }
}

function json(v: Verdict, status: number) {
  return new Response(JSON.stringify(v), {
    status,
    headers: { "content-type": "application/json" },
  });
}
