import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";

import type { Report } from "../../api/client";
import AiNotes from "./AiNotes";

afterEach(cleanup);

const EMPTY: Report["ai"] = {
  status: "ok",
  summary: null,
  resume_skills: [],
  job_skills: [],
  shown_skills: [],
};

const text = (status: Report["ai"]["status"], hasAdvice = false) =>
  render(<AiNotes ai={{ ...EMPTY, status }} hasAdvice={hasAdvice} />).container.textContent;

test("explains why there are no AI notes", () => {
  expect(text("off")).toBe("This report has no AI advice.");
  cleanup();
  expect(text("unavailable")).toContain("Your score is not affected.");
  cleanup();
  expect(text("ok")).toBe("AI had nothing to add to this report.");
});

test("says nothing when the AI only added suggestions", () => {
  expect(text("ok", true)).toBe("");
});
