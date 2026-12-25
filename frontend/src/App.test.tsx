import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";

import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function respond(body: unknown, status: number) {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status }))),
  );
}

async function upload(name = "resume.pdf") {
  const user = userEvent.setup({ applyAccept: false });
  render(<App />);
  await user.upload(screen.getByLabelText("Resume file"), new File(["x"], name));
  return user;
}

const analyzeButton = () => screen.getByRole("button", { name: "Analyze resume" });

test("shows the report after a successful upload", async () => {
  respond(
    {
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
      ],
      warnings: [],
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
  expect(screen.getByRole("list", { name: "Missing skills" })).toHaveTextContent("Docker");
  expect(screen.getByText("If you have used Docker, show where.")).toBeInTheDocument();
  expect(screen.getByText("Python")).toBeInTheDocument();
  expect(screen.getByText("2 years")).toBeInTheDocument();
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
