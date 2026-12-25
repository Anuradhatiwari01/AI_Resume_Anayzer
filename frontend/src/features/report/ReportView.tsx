import { CircleCheck } from "lucide-react";

import type { Report } from "../../api/client";
import AiNotes from "./AiNotes";
import ResumeFacts from "./ResumeFacts";

const CARD = "rounded-2xl border border-zinc-800 p-4";
const PRIORITY_COLOUR = {
  high: "text-amber-400",
  medium: "text-violet-300",
  low: "text-zinc-400",
};

function Breakdown({ parts }: { parts: Report["components"] }) {
  return (
    <div className={`${CARD} space-y-5`}>
      <h2 className="font-semibold">How the score is made</h2>
      {parts.map((part) => (
        <div key={part.key}>
          <div className="flex justify-between gap-4">
            <span>
              {part.label} <span className="text-sm text-zinc-400">{part.weight}% of score</span>
            </span>
            <span className="font-semibold">
              {part.score}
              <span className="sr-only"> out of 100</span>
            </span>
          </div>
          <div aria-hidden className="mt-2 h-2 rounded-full bg-zinc-800">
            <div className="h-2 rounded-full bg-violet-500" style={{ width: `${part.score}%` }} />
          </div>
          <p className="mt-2 text-sm text-zinc-400">{part.explanation}</p>
          {part.evidence.length > 0 && (
            <details className="mt-1 text-sm">
              <summary className="cursor-pointer text-violet-300">Show proof</summary>
              <ul className="mt-2 space-y-1 break-words text-zinc-400">
                {part.evidence.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </details>
          )}
        </div>
      ))}
    </div>
  );
}

function MissingSkills({ missing }: { missing: Report["skills"]["missing"] }) {
  if (missing.length === 0) return null;
  return (
    <div className={CARD}>
      <h2 className="font-semibold">Missing skills</h2>
      <ul aria-label="Missing skills" className="mt-3 flex flex-wrap gap-2">
        {missing.map((skill) => (
          <li
            key={skill.name}
            className="rounded-full bg-amber-500/10 px-3 py-1 text-sm text-amber-300"
          >
            {skill.name}
            {skill.importance === "preferred" && " (preferred)"}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Recommendations({ items }: { items: Report["recommendations"] }) {
  return (
    <div className={CARD}>
      <h2 className="font-semibold">What to change</h2>
      {items.length === 0 && <p className="mt-3 text-zinc-400">No changes to suggest.</p>}
      <ul className="mt-3 space-y-4">
        {items.map((item) => (
          <li key={item.id}>
            <p>
              <span className={`mr-2 text-xs uppercase ${PRIORITY_COLOUR[item.priority]}`}>
                {item.source === "ai" ? "AI" : item.priority}
              </span>
              {item.message}
            </p>
            {item.reason !== item.message && (
              <p className="mt-1 text-sm text-zinc-400">{item.reason}</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function ReportView({ report, onReset }: { report: Report; onReset: () => void }) {
  const passed = report.checks.filter((check) => check.passed);
  const isJobMatch = report.score_type === "job_match";

  return (
    <section className="mx-auto max-w-2xl space-y-6 break-words">
      <div className="text-center">
        <p className="truncate text-zinc-400">
          {[report.job_title, report.file_name].filter(Boolean).join(" · ")}
        </p>
        <h1 className="mt-2 text-3xl font-bold">{isJobMatch ? "Job match" : "Resume quality"}</h1>
        <p className="mt-6 text-6xl font-bold text-violet-400">
          {report.overall_score}
          <span className="text-2xl text-zinc-400"> / 100</span>
        </p>
      </div>

      {report.warnings.map((warning) => (
        <p key={warning} role="status" className="text-center text-amber-400">
          {warning}
        </p>
      ))}

      {report.components.length > 1 && <Breakdown parts={report.components} />}
      <MissingSkills missing={report.skills.missing} />
      <Recommendations items={report.recommendations} />
      <AiNotes
        ai={report.ai}
        hasAdvice={report.recommendations.some((item) => item.source === "ai")}
      />

      {passed.length > 0 && (
        <div className={CARD}>
          <h2 className="font-semibold">What already works</h2>
          <ul className="mt-3 space-y-2">
            {passed.map((check) => (
              <li key={check.id} className="flex gap-3">
                <CircleCheck aria-hidden className="shrink-0 text-emerald-400" />
                <span>{check.message}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <ResumeFacts facts={report.resume} />

      <button
        type="button"
        onClick={onReset}
        className="w-full cursor-pointer rounded-2xl border border-zinc-500 py-3 font-semibold hover:border-violet-400"
      >
        Check another resume
      </button>
    </section>
  );
}
