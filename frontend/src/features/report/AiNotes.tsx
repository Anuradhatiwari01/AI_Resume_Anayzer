import type { Report } from "../../api/client";

const WHY_EMPTY = {
  off: "This report has no AI advice.",
  unavailable:
    "AI advice was not available this time. Your score is not affected. To try again later, upload the same file with the same job details.",
  ok: "AI had nothing to add to this report.",
};

type Props = { ai: Report["ai"]; hasAdvice: boolean };

export default function AiNotes({ ai, hasAdvice }: Props) {
  const { summary, resume_skills: skills, job_skills: asked, shown_skills: shown } = ai;
  const empty = !summary && !skills.length && !asked.length && !shown.length;

  // AI suggestions are listed under "What to change", so they count as something added.
  if (ai.status === "ok" && empty && hasAdvice) return null;
  if (ai.status !== "ok" || empty) {
    return (
      <p className="rounded-2xl border border-dashed border-zinc-700 p-4 text-center text-sm text-zinc-400">
        {WHY_EMPTY[ai.status]}
      </p>
    );
  }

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
                <span className="text-zinc-400">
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
      <p className="text-xs text-zinc-400">AI can be wrong. It does not change your score.</p>
    </div>
  );
}
