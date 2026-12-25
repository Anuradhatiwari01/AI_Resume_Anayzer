import type { Report } from "../../api/client";

export default function AiNotes({ ai }: { ai: Report["ai"] }) {
  if (ai.status !== "ok") {
    return (
      <p className="text-center text-sm text-zinc-500">
        {ai.status === "unavailable"
          ? "AI advice was not available. Upload the same file again later to get it."
          : "This report has no AI advice."}
      </p>
    );
  }
  const { summary, resume_skills: skills, job_skills: asked, shown_skills: shown } = ai;
  if (!summary && !skills.length && !asked.length && !shown.length) return null;

  return (
    <div className="space-y-4 rounded-2xl border border-zinc-800 p-4 break-words">
      <h2 className="font-semibold">AI notes</h2>
      {summary && <p>{summary}</p>}
      {shown.length > 0 && (
        <div>
          <h3 className="text-sm text-zinc-400">Missing skills you may show in other words</h3>
          <ul className="mt-1 space-y-1 text-sm">
            {shown.map((item) => (
              <li key={item.name}>
                <span className="text-violet-300">{item.name}:</span> {item.evidence}
              </li>
            ))}
          </ul>
        </div>
      )}
      {asked.length > 0 && (
        <div>
          <h3 className="text-sm text-zinc-400">Also asked for in the job</h3>
          <ul className="mt-1 space-y-1 text-sm">
            {asked.map((skill) => (
              <li key={skill.name}>
                {skill.name}
                <span className="text-zinc-500">
                  {skill.in_resume ? " · in your resume" : " · not found"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
      {skills.length > 0 && (
        <div>
          <h3 className="text-sm text-zinc-400">Other skills in your resume</h3>
          <p className="mt-1 text-sm">{skills.join(", ")}</p>
        </div>
      )}
      <p className="text-xs text-zinc-500">AI can be wrong. It does not change your score.</p>
    </div>
  );
}
