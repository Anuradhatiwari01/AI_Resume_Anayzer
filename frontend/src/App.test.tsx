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

function respond(body: unknown, status: number) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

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
  expect(screen.getByRole("status")).toHaveTextContent("Matching by meaning was unavailable.");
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
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))),
  );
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
  const fetch = vi.fn((_: string, init?: RequestInit) =>
    Promise.resolve(
      init?.method === "DELETE"
        ? new Response(null, { status: 204 })
        : new Response(JSON.stringify([SUMMARY]), { status: 200 }),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  const user = userEvent.setup();
  show("/reports");

  await user.click(await screen.findByRole("button", { name: "Delete Backend Developer" }));
  expect(fetch).toHaveBeenCalledTimes(1);
  await user.click(screen.getByRole("button", { name: "Confirm delete" }));

  expect(await screen.findByText(/Nothing yet/)).toBeInTheDocument();
});

test("sends the same owner token with every request", async () => {
  const fetch = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(() =>
    Promise.resolve(new Response("[]", { status: 200 })),
  );
  vi.stubGlobal("fetch", fetch);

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
});
