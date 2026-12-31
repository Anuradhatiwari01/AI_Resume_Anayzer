import { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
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
  const [more, setMore] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  // Shown beside the button, far below the other messages.
  const [moreError, setMoreError] = useState("");
  // Read out by screen readers.
  const [notice, setNotice] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    listReports().then(
      (page) => {
        setItems(page.items);
        setMore(page.more);
      },
      (error) => setProblem({ message: errorText(error), retry: canRetry(error) }),
    );
  }, [attempt]);

  function reload() {
    setProblem(null);
    setAttempt(attempt + 1);
  }

  async function loadMore() {
    if (loadingMore) return;
    setLoadingMore(true);
    setMoreError("");
    setNotice("");
    try {
      const page = await listReports(items?.at(-1));
      // Drawn at once, so that the new links exist to take the focus.
      flushSync(() => {
        setItems((current) => [...(current ?? []), ...page.items]);
        setMore(page.more);
        setNotice("More reports loaded.");
      });
      // The button is gone after the last page, so focus moves to the first new report.
      if (!page.more && page.items[0]) {
        document.querySelector<HTMLElement>(`a[href="/reports/${page.items[0].id}"]`)?.focus();
      }
    } catch (error) {
      // The button stays, so it is the way to try again.
      setMoreError(errorText(error));
    } finally {
      setLoadingMore(false);
    }
  }

  async function remove(id: string) {
    setProblem(null);
    setNotice("");
    try {
      await deleteReport(id);
      setItems((current) => current?.filter((item) => item.id !== id) ?? null);
      setNotice("Report deleted.");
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
        {notice}
      </p>
      {problem && (
        <div className="mb-4">
          <ErrorMessage message={problem.message} onRetry={problem.retry ? reload : undefined} />
        </div>
      )}
      {items === null && !problem && <Loading text="Loading..." />}
      {items?.length === 0 && !more && (
        <p className="text-center text-zinc-400">
          Nothing yet.{" "}
          <Link to="/" className="text-violet-300 underline">
            Check a resume
          </Link>
        </p>
      )}
      {items && <HistoryList items={items} onDelete={remove} />}
      {more && (
        <div className="mt-6 space-y-3 text-center">
          {moreError && <ErrorMessage message={moreError} />}
          {/* aria-disabled, not disabled, which would drop the focus. */}
          <button
            type="button"
            onClick={loadMore}
            aria-disabled={loadingMore}
            className="cursor-pointer rounded-xl border border-zinc-500 px-4 py-2 font-semibold hover:border-violet-400 aria-disabled:cursor-default aria-disabled:opacity-60"
          >
            {loadingMore ? "Loading..." : "Load more"}
          </button>
        </div>
      )}
    </section>
  );
}
