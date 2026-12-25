import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import { canRetry, errorText, getReport, type Report } from "../api/client";
import { ErrorMessage, Loading } from "../components/states";
import { useTitle } from "../components/useTitle";
import ReportView from "../features/report/ReportView";

type Loaded = { key: string; report?: Report; error?: string; retry?: boolean };

export default function ReportPage() {
  useTitle("Report");
  const { id = "" } = useParams();
  const navigate = useNavigate();
  // A report just made is passed along; after a refresh it is fetched again.
  const passed = useLocation().state as Report | null;
  const [attempt, setAttempt] = useState(0);
  const [loaded, setLoaded] = useState<Loaded>({ key: "" });
  const key = `${id}:${attempt}`;
  const current = loaded.key === key ? loaded : null;
  const report = passed?.id === id ? passed : current?.report;

  useEffect(() => {
    if (passed?.id === id) return;
    let wanted = true;
    getReport(id).then(
      (found) => wanted && setLoaded({ key, report: found }),
      (problem) =>
        wanted && setLoaded({ key, error: errorText(problem), retry: canRetry(problem) }),
    );
    return () => {
      wanted = false;
    };
  }, [id, key, passed]);

  if (report) return <ReportView report={report} onReset={() => navigate("/")} />;
  if (!current?.error) return <Loading text="Loading report..." />;
  return (
    <div className="space-y-4 text-center">
      <ErrorMessage
        message={current.error}
        onRetry={current.retry ? () => setAttempt(attempt + 1) : undefined}
      />
      <Link to="/" className="inline-block text-violet-300 underline">
        Check a resume
      </Link>
    </div>
  );
}
