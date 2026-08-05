// Typed client for the Satya backend (FastAPI). Base URL is configurable so the
// same build points at localhost in dev and a deployed API in prod.
export const API_BASE =
  process.env.NEXT_PUBLIC_SATYA_API?.replace(/\/$/, "") || "http://localhost:8000";

// ---- response shapes (mirror app/services/analysis.py + routes) ----
export interface RecommendedFix {
  feature: string;
  message: string;
  new_risk: number;
  delta: number;
}
export interface Clarification {
  attribute: string;
  question: string;
  kind?: "mismatch" | string;      // "mismatch" clarifications carry observed/stated
  observed?: string | number;
  stated?: string | number;
  source?: string;                 // "ocr" | "vision" | ...
}
// A verified image<->text contradiction (Phase 2 zero-shot / Phase 3 OCR)
export interface Finding {
  attribute: string;               // primary_color | fabric | price | pattern
  stated: string | number;
  observed: string | number;
  confidence: number;
  source?: string;                 // "ocr" | model backend name
}
// Gated vision-LLM explanation (Phase 4)
export interface Explanation {
  issue: string;
  fix: string;
  source?: string;                 // "groq" | "template"
  trigger?: "finding" | "high_risk";
}
export interface RiskStatus {
  sku_id: string;
  known: boolean;
  risk_score: number | null;
  risk_tier: "LOW" | "MEDIUM" | "HIGH" | "UNKNOWN" | null;
  confidence?: number;
  confidence_tier?: "HIGH" | "MEDIUM" | "LOW";
  action: "APPROVE" | "SUGGEST_FIX" | "STRONG_FIX" | "ASK_CLARIFICATION" | null;
  recommended_fix: RecommendedFix | null;
  recommended_fixes?: RecommendedFix[];   // top-N ranked; [0] === recommended_fix
  clarification: Clarification | null;
  findings?: Finding[];
  explanation?: Explanation | null;
  updating: boolean;
  version?: number;
  computed_at?: string | null;
}
export interface CatalogListing {
  sku_id: string;
  title: string;
  category: string;
  state: string;
  score: number | null;
  confidence_tier: string | null;
  action: string | null;
  return_count: number;
  updating: boolean;
}
export interface CatalogHealth {
  listings: CatalogListing[];
  avg_risk: number;
  count: number;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function authHeaders(token: string): HeadersInit {
  return { "Content-Type": "application/json", Authorization: `Bearer ${token}` };
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

// ---- auth ----
export async function login(username: string, password: string): Promise<string> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await handle<{ access_token?: string; token?: string }>(res);
  return (data.access_token ?? data.token)!;
}

// ---- listings ----
export interface ListingInput {
  sku_id: string;
  category: string;
  price: number;
  title?: string;
  description?: string;
  product_type?: string;
  gender?: string;
  fabric?: string;
  fit?: string;
  pattern?: string;
  sleeve?: string;
  neck?: string;
  occasion?: string;
  brand?: string;
  primary_color?: string;
  // fabric_stated + color_specificity are derived server-side from the listing copy,
  // so they are intentionally not part of the client payload.
  size_chart_complete?: boolean;
  photo_color_match?: number;
  photo_fit_match?: number;
  image_refs?: string[];           // from uploadImages(); fused into identity + verified
}

// Upload product images -> content-addressed refs to pass in ListingInput.image_refs.
export async function uploadImages(token: string, files: File[]): Promise<string[]> {
  const form = new FormData();
  for (const f of files) form.append("files", f);
  const res = await fetch(`${API_BASE}/listing/image`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` }, // browser sets multipart boundary
    body: form,
  });
  const data = await handle<{ image_refs: string[] }>(res);
  return data.image_refs;
}

export async function analyzeListing(token: string, body: ListingInput, lang?: string) {
  const res = await fetch(`${API_BASE}/listing/analyze`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ ...body, lang }),
  });
  return handle<{ sku_id: string; state: string; job_id: number; analysis: string }>(res);
}

export async function getRisk(token: string, sku: string): Promise<RiskStatus> {
  const res = await fetch(`${API_BASE}/risk/sku/${encodeURIComponent(sku)}`, {
    headers: authHeaders(token),
  });
  return handle<RiskStatus>(res);
}

export async function acceptFix(token: string, sku_id: string, feature: string, lang?: string) {
  const res = await fetch(`${API_BASE}/recommendation/accept`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ sku_id, feature, lang }),
  });
  return handle<{ sku_id: string; applied: string; job_id: number }>(res);
}

export async function answerClarification(
  token: string,
  sku_id: string,
  attribute: string,
  value: unknown = true,
  lang?: string
) {
  const res = await fetch(`${API_BASE}/clarification/answer`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ sku_id, attribute, value, lang }),
  });
  return handle<{ sku_id: string; answered: string; job_id: number }>(res);
}

export async function catalogHealth(token: string): Promise<CatalogHealth> {
  const res = await fetch(`${API_BASE}/catalog/health`, { headers: authHeaders(token) });
  return handle<CatalogHealth>(res);
}

// ---- support tickets ----
export interface Ticket {
  id: number;
  seller_id: string;
  category: string;
  severity: string;
  title: string;
  body: string;
  sku_id: string | null;
  status: string;
  source: string;
  created_at: string;
  updated_at: string;
}
export async function createTicket(
  token: string,
  body: { title: string; body: string; sku_id?: string | null; source?: string }
): Promise<Ticket> {
  const res = await fetch(`${API_BASE}/support/ticket`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(body),
  });
  return handle<Ticket>(res);
}
export async function listTickets(token: string): Promise<Ticket[]> {
  const res = await fetch(`${API_BASE}/support/tickets`, { headers: authHeaders(token) });
  return (await handle<{ tickets: Ticket[] }>(res)).tickets;
}
export async function setTicketStatus(token: string, id: number, status: string): Promise<Ticket> {
  const res = await fetch(`${API_BASE}/support/ticket/${id}/status`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ status }),
  });
  return handle<Ticket>(res);
}

// ---- assistant chatbot ----
export interface SuggestedTicket {
  title: string;
  body: string;
  category: string;
  severity: string;
}
export interface ChatReply {
  reply: string;
  sources?: string[];
  blocked: string | null;      // "safety" | "scope" | null
  can_escalate: boolean;
  suggested_ticket: SuggestedTicket | null;
}
export async function chat(
  token: string,
  message: string,
  history: { role: string; content: string }[] = [],
  sku_id?: string | null,
  lang?: string
): Promise<ChatReply> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ message, history, sku_id: sku_id ?? null, lang }),
  });
  return handle<ChatReply>(res);
}

export async function transcribeVoice(
  token: string,
  file: File,
  language: string
): Promise<{ text: string; source: string }> {
  const form = new FormData();
  form.append("file", file);
  form.append("language", language);
  const res = await fetch(`${API_BASE}/voice/transcribe`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` }, // let the browser set the multipart boundary
    body: form,
  });
  return handle<{ text: string; source: string }>(res);
}

// ---- live status: SSE over fetch (supports the Bearer header, unlike EventSource) ----
// Calls onUpdate for each pushed status frame. Returns a cancel function.
export function streamStatus(
  token: string,
  sku: string,
  onUpdate: (s: RiskStatus) => void,
  onError?: (e: unknown) => void
): () => void {
  const controller = new AbortController();
  (async () => {
    try {
      const res = await fetch(`${API_BASE}/listing/${encodeURIComponent(sku)}/stream`, {
        headers: { Authorization: `Bearer ${token}` },
        signal: controller.signal,
      });
      if (!res.ok || !res.body) throw new ApiError(res.status, "stream failed");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buf = "";
      for (; ;) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const frames = buf.split("\n\n");
        buf = frames.pop() ?? "";
        for (const frame of frames) {
          const dataLine = frame.split("\n").find((l) => l.startsWith("data:"));
          if (dataLine) {
            try {
              onUpdate(JSON.parse(dataLine.slice(5).trim()));
            } catch {
              /* skip malformed frame */
            }
          }
        }
      }
    } catch (e) {
      if (!controller.signal.aborted) onError?.(e);
    }
  })();
  return () => controller.abort();
}