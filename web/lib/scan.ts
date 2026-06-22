// Scanclaw detection engine — TypeScript port of the deterministic (regex +
// checksum) pass from scanclaw/detectors.py and the segment reader from
// scanclaw/reader.py. This lets the web demo run fully serverless (e.g. on
// Vercel) with no Python and no child processes — the same verdict shape the
// CLI produces.
//
// The local-model pass (Ollama) only exists in the Python CLI; the hosted demo
// uses this deterministic engine, which still catches SSNs, cards, keys, etc.

export type Finding = {
  category: string;
  severity: "high" | "medium" | "low";
  location: string;
  preview: string; // shape-only redaction, never the raw value
  source: "regex";
  confidence: number;
};

export type Verdict = {
  ok: boolean;
  decision: "clean" | "flagged" | "error";
  filetype: string;
  scanned_segments: number;
  model_used: boolean;
  model_note: string;
  duration_ms: number;
  findings: Finding[];
  error?: string;
};

// ---------------------------------------------------------------------------
// Redaction + checksums
// ---------------------------------------------------------------------------

function isAlnum(ch: string): boolean {
  return /[A-Za-z0-9]/.test(ch);
}

export function redact(value: string, keepLast = 0): string {
  const chars = value.split("");
  const n = chars.length;
  for (let i = 0; i < n; i++) {
    if (isAlnum(chars[i])) {
      if (keepLast && i >= n - keepLast) continue;
      chars[i] = "*";
    }
  }
  return chars.join("");
}

export function luhnValid(number: string): boolean {
  const digits = number.replace(/\D/g, "").split("").map(Number);
  if (digits.length < 12) return false;
  let total = 0;
  for (let i = 0; i < digits.length; i++) {
    let d = digits[digits.length - 1 - i];
    if (i % 2 === 1) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    total += d;
  }
  return total % 10 === 0;
}

export function ssnPlausible(match: string): boolean {
  const d = match.replace(/\D/g, "");
  if (d.length !== 9) return false;
  const area = d.slice(0, 3);
  const group = d.slice(3, 5);
  const serial = d.slice(5);
  if (area === "000" || area === "666" || area[0] === "9") return false;
  if (group === "00" || serial === "0000") return false;
  return true;
}

// ---------------------------------------------------------------------------
// Detectors (mirror of scanclaw/detectors.py)
// ---------------------------------------------------------------------------

type Detector = {
  category: string;
  severity: "high" | "medium" | "low";
  pattern: RegExp; // must be global
  keepLast?: number;
  validate?: (m: string) => boolean;
};

const DETECTORS: Detector[] = [
  {
    category: "ssn",
    severity: "high",
    pattern: /\b\d{3}-\d{2}-\d{4}\b|\b\d{3}\s\d{2}\s\d{4}\b/g,
    keepLast: 4,
    validate: ssnPlausible,
  },
  {
    category: "credit_card",
    severity: "high",
    pattern: /\b(?:\d[ -]?){13,19}\b/g,
    keepLast: 4,
    validate: luhnValid,
  },
  {
    category: "aws_access_key",
    severity: "high",
    pattern: /\b(?:AKIA|ASIA|AGPA|AIDA)[A-Z0-9]{16}\b/g,
    keepLast: 4,
  },
  {
    category: "private_key",
    severity: "high",
    pattern: /-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----/g,
  },
  {
    category: "jwt",
    severity: "medium",
    pattern: /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b/g,
  },
  {
    category: "api_token",
    severity: "high",
    pattern:
      /\b(?:(?:sk|pk|rk)(?:[-_](?:live|test))?|ghp|gho|ghs|github_pat|xox[baprs])[-_][A-Za-z0-9]{16,}\b/g,
    keepLast: 4,
  },
  {
    category: "iban",
    severity: "high",
    pattern: /\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b/g,
    keepLast: 4,
  },
  {
    category: "passport",
    severity: "high",
    pattern: /\bpassport(?:\s*(?:no|number|#))?\b\s*[:#-]?\s*([A-Z0-9]{6,9})\b/gi,
    keepLast: 2,
  },
  {
    category: "email",
    severity: "low",
    pattern: /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g,
  },
  {
    category: "phone",
    severity: "low",
    pattern: /\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b/g,
  },
  {
    category: "date_of_birth",
    severity: "medium",
    pattern:
      /\b(?:dob|date of birth|d\.o\.b\.?)\b\s*[:#-]?\s*\d{1,4}[/-]\d{1,2}[/-]\d{1,4}/gi,
  },
];

// ---------------------------------------------------------------------------
// Segment reader (mirror of scanclaw/reader.py, text formats only)
// ---------------------------------------------------------------------------

type Segment = { label: string; text: string; row?: number; col?: string };

function looksLikeHeader(row: string[]): boolean {
  if (!row.length) return false;
  let nonNumeric = 0;
  for (const raw of row) {
    const cell = raw.trim();
    if (!cell) continue;
    if (Number.isNaN(Number(cell.replace(/,/g, "")))) nonNumeric++;
  }
  return nonNumeric >= Math.max(1, Math.floor(row.length / 2));
}

// Minimal RFC-ish CSV row parser (handles quoted fields + the delimiter).
function parseCsv(text: string, delim: string): string[][] {
  const rows: string[][] = [];
  let field = "";
  let row: string[] = [];
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i++;
        } else inQuotes = false;
      } else field += ch;
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === delim) {
      row.push(field);
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else if (ch === "\r") {
      // ignore; \n handles row end
    } else field += ch;
  }
  if (field.length || row.length) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

function readDelimited(text: string, delim: string): Segment[] {
  const segs: Segment[] = [];
  const rows = parseCsv(text, delim);
  if (!rows.length) return segs;
  const header = rows[0];
  const hasHeader = looksLikeHeader(header);
  const start = hasHeader ? 1 : 0;
  for (let r = start; r < rows.length; r++) {
    const rowIdx = r - start + 1;
    const cols = rows[r];
    for (let c = 0; c < cols.length; c++) {
      const cell = (cols[c] ?? "").trim();
      if (!cell) continue;
      const colName =
        hasHeader && c < header.length && header[c].trim()
          ? header[c].trim()
          : `col${c + 1}`;
      segs.push({
        label: `row ${rowIdx}, col '${colName}'`,
        text: cell,
        row: rowIdx,
        col: colName,
      });
    }
  }
  return segs;
}

function readLines(text: string): Segment[] {
  const segs: Segment[] = [];
  text.split("\n").forEach((line, i) => {
    if (line.trim()) segs.push({ label: `line ${i + 1}`, text: line, row: i + 1 });
  });
  return segs;
}

function readJson(text: string): Segment[] {
  const segs: Segment[] = [];
  const walk = (node: unknown, path: string) => {
    if (node && typeof node === "object") {
      if (Array.isArray(node)) {
        node.forEach((v, i) => walk(v, `${path}[${i}]`));
      } else {
        for (const [k, v] of Object.entries(node as Record<string, unknown>)) {
          walk(v, path ? `${path}.${k}` : k);
        }
      }
    } else {
      const val = String(node);
      if (val.trim()) segs.push({ label: `field '${path}'`, text: val, col: path });
    }
  };
  try {
    walk(JSON.parse(text), "");
  } catch {
    return readLines(text);
  }
  return segs;
}

function extOf(filename: string): string {
  const m = filename.toLowerCase().match(/\.([a-z0-9]+)$/);
  return m ? m[1] : "";
}

function readSegments(text: string, filename: string): { segments: Segment[]; filetype: string } {
  const ext = extOf(filename);
  if (ext === "csv") return { segments: readDelimited(text, ","), filetype: "csv" };
  if (ext === "tsv") return { segments: readDelimited(text, "\t"), filetype: "tsv" };
  if (ext === "json" || ext === "jsonl")
    return { segments: readJson(text), filetype: "json" };
  return { segments: readLines(text), filetype: "text" };
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

export function scan(text: string, filename = "input.txt"): Verdict {
  const started = Date.now();
  const { segments, filetype } = readSegments(text, filename);

  const findings: Finding[] = [];
  for (const seg of segments) {
    for (const det of DETECTORS) {
      det.pattern.lastIndex = 0;
      let m: RegExpExecArray | null;
      while ((m = det.pattern.exec(seg.text)) !== null) {
        const value = m[0];
        if (m.index === det.pattern.lastIndex) det.pattern.lastIndex++; // avoid zero-width loop
        if (det.validate && !det.validate(value)) continue;
        findings.push({
          category: det.category,
          severity: det.severity,
          location: seg.label,
          preview: redact(value, det.keepLast ?? 0),
          source: "regex",
          confidence: 1,
        });
      }
    }
  }

  return {
    ok: true,
    decision: findings.length ? "flagged" : "clean",
    filetype,
    scanned_segments: segments.length,
    model_used: false,
    model_note: "deterministic engine (regex + checksum)",
    duration_ms: Math.max(0, Date.now() - started),
    findings,
  };
}
