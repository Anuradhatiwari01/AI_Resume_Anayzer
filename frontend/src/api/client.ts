import { ownerToken } from "./owner";
import type { components } from "./schema";

export type Report = components["schemas"]["Report"];
export type ReportSummary = components["schemas"]["ReportSummary"];
type ErrorResponse = components["schemas"]["ErrorResponse"];

export type Job = { title: string; description: string };

// Empty in development: Vite forwards /api to the backend.
// A closing slash is dropped, or every address would get two.
const BASE_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/+$/, "");
// A sleeping free server needs about a minute to wake up.
const TIMEOUT_MS = 90_000;

export class ApiError extends Error {
  // No status means the server was not reached.
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
  }
}

export function errorText(problem: unknown): string {
  return problem instanceof ApiError ? problem.message : "Something went wrong. Try again.";
}

/** False when asking again would only give the same answer. */
export function canRetry(problem: unknown): boolean {
  const status = problem instanceof ApiError ? problem.status : undefined;
  return status === undefined || status === 429 || status >= 500;
}

export async function isServerUp(timeoutMs: number): Promise<boolean> {
  try {
    const response = await fetch(`${BASE_URL}/api/v1/health`, {
      signal: AbortSignal.timeout(timeoutMs),
    });
    const body = (await response.json()) as components["schemas"]["Health"];
    return response.ok && body.status === "ok";
  } catch {
    return false;
  }
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}/api/v1${path}`, {
      ...init,
      headers: { "X-Owner-Token": ownerToken() },
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new ApiError("Could not reach the server. Check your connection and try again.");
  }
  if (response.ok) return response;

  const body = (await response.json().catch(() => null)) as ErrorResponse | null;
  throw new ApiError(
    body?.error?.message ?? "The server could not handle the request. Try again.",
    response.status,
  );
}

export async function analyzeResume(file: File, job: Job): Promise<Report> {
  const form = new FormData();
  form.append("file", file);
  if (job.title.trim()) form.append("job_title", job.title.trim());
  if (job.description.trim()) form.append("job_description", job.description.trim());

  const response = await request("/analyses", { method: "POST", body: form });
  return (await response.json()) as Report;
}

const PAGE_SIZE = 20;

/** One page of history, newest first. `last` is the oldest report already shown. */
export async function listReports(last?: ReportSummary) {
  // One row more than shown says whether there is another page.
  const query = new URLSearchParams({ limit: String(PAGE_SIZE + 1) });
  if (last) {
    query.set("before", last.created_at);
    query.set("before_id", last.id);
  }
  const rows = (await (await request(`/analyses?${query}`)).json()) as ReportSummary[];
  return { items: rows.slice(0, PAGE_SIZE), more: rows.length > PAGE_SIZE };
}

export async function getReport(id: string): Promise<Report> {
  return (await (await request(`/analyses/${encodeURIComponent(id)}`)).json()) as Report;
}

export async function deleteReport(id: string): Promise<void> {
  await request(`/analyses/${encodeURIComponent(id)}`, { method: "DELETE" });
}
