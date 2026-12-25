const FACTS = [
  ["A score you can check", "See how each part of it was worked out."],
  ["What to change", "Missing skills and fixes, each with a reason."],
  ["No account", "Your file is not saved. Reports are deleted after 30 days."],
] as const;

export function Intro() {
  return (
    <h1 className="mb-8 text-center text-3xl font-bold text-balance sm:text-4xl">
      See how your resume fits a job
    </h1>
  );
}

export function Facts() {
  return (
    <ul className="mx-auto mt-12 grid max-w-2xl gap-4 sm:grid-cols-3">
      {FACTS.map(([title, text]) => (
        <li key={title} className="rounded-2xl border border-zinc-800 p-4">
          <h2 className="font-semibold">{title}</h2>
          <p className="mt-1 text-sm text-zinc-400">{text}</p>
        </li>
      ))}
    </ul>
  );
}
