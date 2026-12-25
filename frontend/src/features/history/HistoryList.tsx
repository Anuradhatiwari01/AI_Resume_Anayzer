import { Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import type { ReportSummary } from "../../api/client";

type Props = { items: ReportSummary[]; onDelete: (id: string) => void };

export default function HistoryList({ items, onDelete }: Props) {
  // Deleting cannot be undone, so it takes a second press.
  const [confirming, setConfirming] = useState<string | null>(null);

  return (
    <ul className="space-y-3">
      {items.map((item) => {
        const name = item.job_title || item.file_name;
        const asked = confirming === item.id;
        return (
          <li
            key={item.id}
            className="flex items-center gap-3 rounded-2xl border border-zinc-800 p-4 sm:gap-4"
          >
            <Link to={`/reports/${item.id}`} className="min-w-0 flex-1 hover:text-violet-300">
              <span className="block truncate font-semibold">{name}</span>
              <span className="block text-sm text-zinc-400">
                {item.score_type === "job_match" ? "Job match" : "Resume quality"} ·{" "}
                {new Date(item.created_at).toLocaleDateString()}
              </span>
            </Link>
            <span className="text-2xl font-bold text-violet-400">
              {item.overall_score}
              <span className="sr-only"> out of 100</span>
            </span>
            {/* One button for both presses, so keyboard focus stays on it. */}
            <button
              type="button"
              aria-label={asked ? undefined : `Delete ${name}`}
              onClick={() => (asked ? onDelete(item.id) : setConfirming(item.id))}
              onBlur={() => setConfirming(null)}
              onKeyDown={(event) => event.key === "Escape" && setConfirming(null)}
              className={
                asked
                  ? "cursor-pointer rounded-lg bg-red-700 px-3 py-1 text-sm"
                  : "cursor-pointer rounded-lg p-2 text-zinc-400 hover:text-red-400"
              }
            >
              {asked ? "Confirm delete" : <Trash2 aria-hidden size={20} />}
            </button>
          </li>
        );
      })}
    </ul>
  );
}
