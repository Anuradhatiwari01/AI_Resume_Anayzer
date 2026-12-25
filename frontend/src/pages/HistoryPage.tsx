import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { canRetry, deleteReport, errorText, listReports, type ReportSummary } from "../api/client";
import { ErrorMessage, Loading } from "../components/states";
import { useTitle } from "../components/useTitle";
import HistoryList from "../features/history/HistoryList";

type Problem = { message: string; retry: boolean };

export default function HistoryPage() {
  useTitle("History");
  const [items, setItems] = useState<ReportSummary[] | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [deleted, setDeleted] = useState(false);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    listReports().then(setItems, (error) =>
      setProblem({ message: errorText(error), retry: canRetry(error) }),
    );
  }, [attempt]);

  function reload() {
    setProblem(null);
    setAttempt(attempt + 1);
  }

  async function remove(id: string) {
    setProblem(null);
    setDeleted(false);
    try {
      await deleteReport(id);
      setItems((current) => current?.filter((item) => item.id !== id) ?? null);
      setDeleted(true);
      // The pressed button is gone, so focus needs a new place.
      heading.current?.focus();
    } catch (error) {
      setProblem({ message: errorText(error), retry: false });
    }
  }

  return (
    <section className="mx-auto max-w-2xl">
      <h1 ref={heading} tabIndex={-1} className="mb-2 text-center text-3xl font-bold">
        Your reports
      </h1>
      <p className="mb-8 text-center text-sm text-zinc-400">
        Saved for this browser only, for 30 days.
      </p>
      <p role="status" className="sr-only">
        {deleted ? "Report deleted." : ""}
      </p>
      {problem && (
        <div className="mb-4">
          <ErrorMessage message={problem.message} onRetry={problem.retry ? reload : undefined} />
        </div>
      )}
      {items === null && !problem && <Loading text="Loading..." />}
      {items?.length === 0 && (
        <p className="text-center text-zinc-400">
          Nothing yet.{" "}
          <Link to="/" className="text-violet-300 underline">
            Check a resume
          </Link>
        </p>
      )}
      {items && <HistoryList items={items} onDelete={remove} />}
    </section>
  );
}
