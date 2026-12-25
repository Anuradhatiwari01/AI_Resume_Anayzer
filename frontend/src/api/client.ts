import { ownerToken } from "./owner";
import type { components } from "./schema";

export type Report = components["schemas"]["Report"];
export type ReportSummary = components["schemas"]["ReportSummary"];
type ErrorResponse = components["schemas"]["ErrorResponse"];

export type Job = { title: string; description: string };

// Empty in development: Vite forwards /api to the backend.
const BASE_URL = import.meta.env.VITE_API_URL ?? "";
// A sleeping free server needs about a minute to wake up.
const TIMEOUT_MS = 90_000;

export class ApiError extends Error {}

export function errorText(problem: unknown): string {
  return problem instanceof ApiError ? problem.message : "Something went wrong. Try again.";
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
  throw new ApiError(body?.error?.message ?? "The server could not handle the request. Try again.");
}

export async function analyzeResume(file: File, job: Job): Promise<Report> {
  const form = new FormData();
  form.append("file", file);
  if (job.title.trim()) form.append("job_title", job.title.trim());
  if (job.description.trim()) form.append("job_description", job.description.trim());

  const response = await request("/analyses", { method: "POST", body: form });
  return (await response.json()) as Report;
}

export async function listReports(): Promise<ReportSummary[]> {
  return (await (await request("/analyses")).json()) as ReportSummary[];
}

export async function getReport(id: string): Promise<Report> {
  return (await (await request(`/analyses/${encodeURIComponent(id)}`)).json()) as Report;
}

export async function deleteReport(id: string): Promise<void> {
  await request(`/analyses/${encodeURIComponent(id)}`, { method: "DELETE" });
}
