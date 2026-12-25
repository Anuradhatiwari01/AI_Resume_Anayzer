import { useState } from "react";

import { analyzeResume, ApiError, type Job, type Report } from "./api/client";
import ReportView from "./features/report/ReportView";
import UploadPanel from "./features/upload/UploadPanel";

export default function App() {
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze(file: File, job: Job) {
    setLoading(true);
    setError(null);
    try {
      setReport(await analyzeResume(file, job));
    } catch (problem) {
      setError(problem instanceof ApiError ? problem.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <header className="border-b border-white/10 px-6 py-4 font-bold">ResumeLens AI</header>
      <main className="px-6 py-12">
        {report ? (
          <ReportView report={report} onReset={() => setReport(null)} />
        ) : (
          <UploadPanel loading={loading} error={error} onAnalyze={analyze} />
        )}
      </main>
    </>
  );
}
