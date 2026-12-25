import type { components } from "./schema";

export type Report = components["schemas"]["Report"];
type ErrorResponse = components["schemas"]["ErrorResponse"];

// Empty in development: Vite forwards /api to the backend.
const BASE_URL = import.meta.env.VITE_API_URL ?? "";
// A sleeping free server needs about a minute to wake up.
const TIMEOUT_MS = 90_000;

export class ApiError extends Error {}

async function errorMessage(response: Response): Promise<string> {
  const body = (await response.json().catch(() => null)) as ErrorResponse | null;
  return body?.error?.message ?? "The server could not handle the request. Try again.";
}

export type Job = { title: string; description: string };

export async function analyzeResume(file: File, job: Job): Promise<Report> {
  const form = new FormData();
  form.append("file", file);
  if (job.title.trim()) form.append("job_title", job.title.trim());
  if (job.description.trim()) form.append("job_description", job.description.trim());

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}/api/v1/analyses`, {
      method: "POST",
      body: form,
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new ApiError("Could not reach the server. Check your connection and try again.");
  }
  if (!response.ok) throw new ApiError(await errorMessage(response));
  return (await response.json()) as Report;
}
