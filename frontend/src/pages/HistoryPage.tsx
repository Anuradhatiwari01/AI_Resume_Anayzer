import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { deleteReport, errorText, listReports, type ReportSummary } from "../api/client";
import HistoryList from "../features/history/HistoryList";

export default function HistoryPage() {
  const [items, setItems] = useState<ReportSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listReports().then(setItems, (problem) => setError(errorText(problem)));
  }, []);

  async function remove(id: string) {
    setError(null);
    try {
      await deleteReport(id);
      setItems((current) => current?.filter((item) => item.id !== id) ?? null);
    } catch (problem) {
      setError(errorText(problem));
    }
  }

  return (
    <section className="mx-auto max-w-2xl">
      <h1 className="mb-2 text-center text-3xl font-bold">Your reports</h1>
      <p className="mb-8 text-center text-sm text-zinc-500">
        Saved for this browser only, for 30 days.
      </p>
      {error && (
        <p role="alert" className="mb-4 text-center text-red-400">
          {error}
        </p>
      )}
      {items === null && !error && <p className="text-center text-zinc-400">Loading...</p>}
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
