import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, test, vi } from "vitest";

import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function show(path = "/") {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

type Fetch = (url: string, init?: RequestInit) => Promise<Response>;

const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

/** Answers the health check itself, so the returned spy counts only real requests. */
function stubServer(answer: Fetch) {
  const fetch = vi.fn<Fetch>(answer);
  vi.stubGlobal("fetch", (url: string, init?: RequestInit) =>
    url.endsWith("/health") ? json({ status: "ok" }) : fetch(url, init),
  );
  return fetch;
}

const respond = (body: unknown, status: number) => stubServer(() => json(body, status));

async function upload(name = "resume.pdf") {
  const user = userEvent.setup({ applyAccept: false });
  show();
  await user.upload(screen.getByLabelText("Resume file"), new File(["x"], name));
  return user;
}

const analyzeButton = () => screen.getByRole("button", { name: "Analyze resume" });

test("shows the report after a successful upload", async () => {
  respond(
    {
      id: "one",
      file_name: "resume.pdf",
      job_title: "Backend Developer",
      score_type: "job_match",
      overall_score: 72,
      components: [
        {
          key: "required_skills",
          label: "Required skills",
          score: 60,
          weight: 80,
          explanation: "3 of 5 required skills found",
          evidence: ["Python: Built APIs"],
        },
        {
          key: "relevant_experience",
          label: "Relevant experience",
          score: 50,
          weight: 25,
          explanation: "1 of 2 job requirements have a similar line in your resume",
          evidence: ["Build web services → Developed HTTP endpoints"],
        },
        {
          key: "resume_quality",
          label: "Resume quality",
          score: 90,
          weight: 20,
          explanation: "7 of 8 resume checks passed",
          evidence: [],
        },
      ],
      skills: { matched: [], missing: [{ name: "Docker", importance: "required" }] },
      checks: [{ id: "email", passed: true, message: "Email address found." }],
      recommendations: [
        {
          id: "skill:Docker",
          priority: "high",
          message: "If you have used Docker, show where.",
          reason: "The job requires Docker.",
          source: "rule",
        },
        {
          id: "ai:1",
          priority: "low",
          message: "Say how many orders you handled.",
          reason: "Numbers show scale.",
          source: "ai",
        },
      ],
      ai: {
        status: "ok",
        summary: "A backend developer.",
        resume_skills: ["Temporal"],
        job_skills: [{ name: "ClickHouse", importance: "required", in_resume: false }],
        shown_skills: [{ name: "REST APIs", evidence: "Built HTTP endpoints" }],
      },
      warnings: ["Matching by meaning was unavailable."],
      resume: { skills: ["Python"], experience_years: 2, degrees: [] },
    },
    201,
  );
  const user = await upload();

  await user.click(analyzeButton());

  expect(await screen.findByText("Email address found.")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Job match" })).toBeInTheDocument();
  expect(screen.getByText("72")).toBeInTheDocument();
  expect(screen.getByText("3 of 5 required skills found")).toBeInTheDocument();
  expect(screen.getByText("Relevant experience")).toBeInTheDocument();
  expect(screen.getByText("Build web services → Developed HTTP endpoints")).toBeInTheDocument();
  expect(screen.getByText("Matching by meaning was unavailable.")).toHaveAttribute(
    "role",
    "status",
  );
  expect(screen.getByRole("main")).toHaveFocus();
  expect(screen.getByRole("list", { name: "Missing skills" })).toHaveTextContent("Docker");
  expect(screen.getByText("If you have used Docker, show where.")).toBeInTheDocument();
  expect(screen.getByText("Python")).toBeInTheDocument();
  expect(screen.getByText("2 years")).toBeInTheDocument();
  expect(screen.getByText("Say how many orders you handled.")).toHaveTextContent("AI");
  expect(screen.getByText("A backend developer.")).toBeInTheDocument();
  expect(screen.getByText("ClickHouse")).toHaveTextContent("not found");
  expect(screen.getByText("Built HTTP endpoints", { exact: false })).toHaveTextContent("REST APIs");
  expect(screen.getByText("Temporal")).toBeInTheDocument();
});

test("says when the report has no AI advice because the model was unavailable", async () => {
  respond(
    {
      id: "one",
      file_name: "resume.pdf",
      score_type: "resume_quality",
      overall_score: 90,
      components: [],
      skills: { matched: [], missing: [] },
      checks: [],
      recommendations: [],
      warnings: [],
      resume: { skills: [], experience_years: null, degrees: [] },
      ai: {
        status: "unavailable",
        summary: null,
        resume_skills: [],
        job_skills: [],
        shown_skills: [],
      },
    },
    200,
  );

  show("/reports/one");

  expect(await screen.findByText(/AI advice was not available/)).toBeInTheDocument();
});

test("shows the server's message and allows another try", async () => {
  respond({ error: { code: "NO_TEXT_FOUND", message: "Almost no text was found." } }, 422);
  const user = await upload();

  await user.click(analyzeButton());

  expect(await screen.findByRole("alert")).toHaveTextContent("Almost no text was found.");
  expect(analyzeButton()).toBeEnabled();
});

test("does not stay on Analyzing when the server is unreachable", async () => {
  stubServer(() => Promise.reject(new TypeError("Failed to fetch")));
  const user = await upload();

  await user.click(analyzeButton());

  expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the server");
  expect(analyzeButton()).toBeEnabled();
});

test("rejects an unsupported file before sending it", async () => {
  await upload("notes.txt");

  expect(await screen.findByRole("alert")).toHaveTextContent("Only PDF and DOCX");
  expect(analyzeButton()).toBeDisabled();
});

test("waits for a longer job description before analyzing", async () => {
  const user = await upload();

  await user.type(screen.getByLabelText("Job description"), "Too short");

  expect(analyzeButton()).toBeDisabled();
  expect(screen.getByText(/more characters/)).toBeInTheDocument();
});

const SUMMARY = {
  id: "one",
  created_at: "2026-01-02T10:00:00Z",
  file_name: "resume.pdf",
  job_title: "Backend Developer",
  score_type: "job_match",
  overall_score: 72,
};

test("deletes a saved report only after a second press", async () => {
  const fetch = stubServer((_, init) =>
    init?.method === "DELETE"
      ? Promise.resolve(new Response(null, { status: 204 }))
      : json([SUMMARY]),
  );
  const user = userEvent.setup();
  show("/reports");

  await user.click(await screen.findByRole("button", { name: "Delete Backend Developer" }));
  expect(fetch).toHaveBeenCalledTimes(1);
  await user.click(screen.getByRole("button", { name: "Confirm delete" }));

  expect(await screen.findByText(/Nothing yet/)).toBeInTheDocument();
  expect(screen.getByText("Report deleted.")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Your reports" })).toHaveFocus();
});

test("cancels a delete with Escape and keeps focus on the button", async () => {
  const fetch = respond([SUMMARY], 200);
  const user = userEvent.setup();
  show("/reports");

  await user.click(await screen.findByRole("button", { name: "Delete Backend Developer" }));
  await user.keyboard("{Escape}");

  expect(screen.getByRole("button", { name: "Delete Backend Developer" })).toHaveFocus();
  expect(fetch).toHaveBeenCalledTimes(1);
});

const summaries = (first: number, count: number) =>
  Array.from({ length: count }, (_, index) => ({
    ...SUMMARY,
    id: `${first + index}`,
    job_title: `Job ${first + index}`,
    created_at: `2026-01-02T10:00:00.${first + index}+05:30`,
  }));

test("loads older reports until there are none left", async () => {
  // 21 rows: 20 to show and one that says there are more.
  const fetch = stubServer((url) =>
    json(url.includes("before") ? summaries(21, 2) : summaries(1, 21)),
  );
  const user = userEvent.setup();
  show("/reports");

  const button = await screen.findByRole("button", { name: "Load more" });
  expect(screen.getAllByRole("listitem")).toHaveLength(20);
  await user.click(button);

  expect(await screen.findByText("Job 22")).toBeInTheDocument();
  expect(screen.getAllByRole("listitem")).toHaveLength(22);
  expect(screen.queryByRole("button", { name: "Load more" })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: /Job 21/ })).toHaveFocus();
  const asked = new URL(fetch.mock.lastCall![0], "http://localhost").searchParams;
  expect(asked.get("before")).toBe("2026-01-02T10:00:00.20+05:30");
  expect(asked.get("before_id")).toBe("20");
});

test("keeps the list when loading more fails, and can try again", async () => {
  const fetch = respond(summaries(1, 21), 200);
  const user = userEvent.setup();
  show("/reports");
  const button = await screen.findByRole("button", { name: "Load more" });

  fetch.mockImplementationOnce(() => json({ error: { message: "Server trouble." } }, 500));
  await user.click(button);

  expect(await screen.findByRole("alert")).toHaveTextContent("Server trouble.");
  expect(screen.getAllByRole("listitem")).toHaveLength(20);
  fetch.mockImplementationOnce(() => json(summaries(21, 1)));
  await user.click(button);
  expect(await screen.findByText("Job 21")).toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

test("loads the history again after a server error", async () => {
  const fetch = respond([SUMMARY], 200);
  fetch.mockImplementationOnce(() => json({ error: { message: "Server trouble." } }, 500));
  const user = userEvent.setup();
  show("/reports");

  expect(await screen.findByRole("alert")).toHaveTextContent("Server trouble.");
  await user.click(screen.getByRole("button", { name: "Try again" }));

  expect(await screen.findByText("Backend Developer")).toBeInTheDocument();
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

test("loads a report again after the server was unreachable", async () => {
  const fetch = stubServer(() => Promise.reject(new TypeError("Failed to fetch")));
  const user = userEvent.setup();
  show("/reports/one");

  await user.click(await screen.findByRole("button", { name: "Try again" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the server");
  expect(fetch).toHaveBeenCalledTimes(2);
});

test("says what the app does and names the page", () => {
  respond([], 200);
  show();

  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("fits a job");
  expect(screen.getByRole("button", { name: /Drop a file or click to choose/ })).toHaveAttribute(
    "tabindex",
    "0",
  );
  expect(document.title).toBe("ResumeLens AI");
  expect(screen.getByText(/goes to Groq/)).toHaveTextContent("deleted after 30 days");
});

test("forgets the last error when another file is chosen", async () => {
  respond({ error: { message: "Almost no text was found." } }, 422);
  const user = await upload();
  await user.click(analyzeButton());
  await screen.findByRole("alert");

  await user.click(screen.getByRole("button", { name: "Remove file" }));

  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

test("sends the same owner token with every request", async () => {
  const fetch = respond([], 200);

  show("/reports");
  await screen.findByText(/Nothing yet/);
  cleanup();
  show("/reports");
  await screen.findByText(/Nothing yet/);

  const tokens = fetch.mock.calls.map(([, init]) =>
    new Headers(init?.headers).get("X-Owner-Token"),
  );
  expect(tokens[0]).toMatch(/^[A-Za-z0-9_-]{43}$/);
  expect(tokens[1]).toBe(tokens[0]);
});

test("says when a report no longer exists", async () => {
  respond({ error: { code: "NOT_FOUND", message: "This report does not exist." } }, 404);

  show("/reports/gone");

  expect(await screen.findByRole("alert")).toHaveTextContent("This report does not exist.");
  expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();
});
