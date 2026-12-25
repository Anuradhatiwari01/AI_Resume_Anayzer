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
      {items.map((item) => (
        <li
          key={item.id}
          className="flex items-center gap-4 rounded-2xl border border-zinc-800 p-4"
        >
          <Link to={`/reports/${item.id}`} className="min-w-0 flex-1 hover:text-violet-300">
            <span className="block truncate font-semibold">{item.job_title || item.file_name}</span>
            <span className="block text-sm text-zinc-400">
              {item.score_type === "job_match" ? "Job match" : "Resume quality"} ·{" "}
              {new Date(item.created_at).toLocaleDateString()}
            </span>
          </Link>
          <span className="text-2xl font-bold text-violet-400">{item.overall_score}</span>
          {confirming === item.id ? (
            <button
              type="button"
              onClick={() => onDelete(item.id)}
              onBlur={() => setConfirming(null)}
              autoFocus
              className="cursor-pointer rounded-lg bg-red-600 px-3 py-1 text-sm"
            >
              Confirm delete
            </button>
          ) : (
            <button
              type="button"
              aria-label={`Delete ${item.job_title || item.file_name}`}
              onClick={() => setConfirming(item.id)}
              className="cursor-pointer text-zinc-500 hover:text-red-400"
            >
              <Trash2 size={20} />
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}
