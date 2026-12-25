import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { analyzeResume, errorText, type Job } from "../api/client";
import UploadPanel from "../features/upload/UploadPanel";

export default function UploadPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze(file: File, job: Job) {
    setLoading(true);
    setError(null);
    try {
      const report = await analyzeResume(file, job);
      navigate(`/reports/${report.id}`, { state: report });
    } catch (problem) {
      setError(errorText(problem));
      setLoading(false);
    }
  }

  return <UploadPanel loading={loading} error={error} onAnalyze={analyze} />;
}
