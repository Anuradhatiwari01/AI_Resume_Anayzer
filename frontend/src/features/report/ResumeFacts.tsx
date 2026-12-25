import type { Report } from "../../api/client";

export default function ResumeFacts({ facts }: { facts: Report["resume"] }) {
  const years = facts.experience_years;
  const rows = [
    ["Experience", years === null ? "Not found" : `${years} ${years === 1 ? "year" : "years"}`],
    ["Education", facts.degrees.join(", ") || "Not found"],
  ];

  return (
    <div className="rounded-2xl border border-zinc-800 p-4">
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
