import { CircleCheck, CircleX } from "lucide-react";

import type { Report } from "../../api/client";

function ResumeFacts({ facts }: { facts: Report["resume"] }) {
  const years = facts.experience_years;
  const rows = [
    ["Experience", years === null ? "Not found" : `${years} ${years === 1 ? "year" : "years"}`],
    ["Education", facts.degrees.join(", ") || "Not found"],
  ];

  return (
    <div className="mt-8 rounded-2xl border border-zinc-800 p-4">
      <h2 className="font-semibold">Read from your resume</h2>
      <dl className="mt-3 space-y-1">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4">
            <dt className="text-zinc-400">{label}</dt>
            <dd className="text-right">{value}</dd>
          </div>
        ))}
      </dl>
      <ul aria-label="Skills" className="mt-3 flex flex-wrap gap-2">
        {facts.skills.map((skill) => (
          <li
            key={skill}
            className="rounded-full bg-violet-500/10 px-3 py-1 text-sm text-violet-300"
          >
            {skill}
          </li>
        ))}
        {facts.skills.length === 0 && <li className="text-zinc-400">No known skills found</li>}
      </ul>
    </div>
  );
}

export default function ReportView({ report, onReset }: { report: Report; onReset: () => void }) {
  // Problems first.
  const checks = [...report.checks].sort((a, b) => Number(a.passed) - Number(b.passed));

  return (
    <section className="mx-auto max-w-2xl">
      <p className="truncate text-center text-zinc-400">{report.file_name}</p>
      <h1 className="mt-2 text-center text-3xl font-bold">Resume quality</h1>
      <p className="mt-6 text-center text-6xl font-bold text-violet-400">
        {report.overall_score}
        <span className="text-2xl text-zinc-500"> / 100</span>
      </p>

      <ResumeFacts facts={report.resume} />

      <ul className="mt-8 space-y-3">
        {checks.map((check) => (
          <li key={check.id} className="flex gap-3 rounded-2xl border border-zinc-800 p-4">
            {check.passed ? (
              <CircleCheck aria-label="Passed" className="shrink-0 text-emerald-400" />
            ) : (
              <CircleX aria-label="Failed" className="shrink-0 text-amber-400" />
            )}
            <span>{check.message}</span>
          </li>
        ))}
      </ul>

      <button
        type="button"
        onClick={onReset}
        className="mt-8 w-full cursor-pointer rounded-2xl border border-zinc-700 py-3 font-semibold hover:border-violet-500"
      >
        Check another resume
      </button>
    </section>
  );
}
