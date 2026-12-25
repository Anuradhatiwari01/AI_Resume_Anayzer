import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";

import { errorText, getReport, type Report } from "../api/client";
import ReportView from "../features/report/ReportView";

export default function ReportPage() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  // A report just made is passed along; after a refresh it is fetched again.
  const passed = useLocation().state as Report | null;
  const [loaded, setLoaded] = useState<{ id: string; report?: Report; error?: string }>({ id });
  const report = passed?.id === id ? passed : loaded.id === id ? loaded.report : undefined;
  const error = loaded.id === id ? loaded.error : undefined;

  useEffect(() => {
    if (passed?.id === id) return;
    let current = true;
    getReport(id).then(
      (found) => current && setLoaded({ id, report: found }),
      (problem) => current && setLoaded({ id, error: errorText(problem) }),
    );
    return () => {
      current = false;
    };
  }, [id, passed]);

  if (report) return <ReportView report={report} onReset={() => navigate("/")} />;
  if (!error) return <p className="text-center text-zinc-400">Loading report...</p>;
  return (
    <div className="space-y-4 text-center">
      <p role="alert" className="text-red-400">
        {error}
      </p>
      <Link to="/" className="text-violet-300 underline">
        Check a resume
      </Link>
    </div>
  );
}
