import { FileText, Loader2, Trash2, UploadCloud } from "lucide-react";
import { useState } from "react";
import { useDropzone } from "react-dropzone";

import type { Job } from "../../api/client";
import { ACCEPTED_TYPES, MIN_JOB_CHARS, validateFile } from "./validateFile";

type Props = {
  loading: boolean;
  error: string | null;
  onAnalyze: (file: File, job: Job) => void;
};

export default function UploadPanel({ loading, error, onAnalyze }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [job, setJob] = useState<Job>({ title: "", description: "" });
  const length = job.description.trim().length;
  const tooShort = length > 0 && length < MIN_JOB_CHARS;

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    accept: ACCEPTED_TYPES,
    multiple: false,
    disabled: loading,
    onDrop: (accepted, rejected) => {
      const next = accepted[0] ?? rejected[0]?.file;
      if (!next) return;
      const problem = validateFile(next);
      setFileError(problem);
      setFile(problem ? null : next);
    },
  });

  const message = fileError ?? error;

  return (
    <section className="mx-auto max-w-2xl">
      <h1 className="mb-8 text-center text-3xl font-bold sm:text-4xl">Upload your resume</h1>

      <div
        {...getRootProps()}
        className={`cursor-pointer rounded-3xl border-2 border-dashed p-10 text-center transition ${
          isDragActive ? "border-violet-500 bg-violet-500/10" : "border-zinc-700"
        }`}
      >
        <input {...getInputProps({ "aria-label": "Resume file" })} />
        <UploadCloud size={48} className="mx-auto mb-4 text-violet-500" />
        <p className="text-lg font-semibold">Drop a file or click to choose</p>
        <p className="mt-2 text-zinc-400">PDF or DOCX, up to 5 MB</p>
      </div>

      {file && (
        <div className="mt-6 flex items-center gap-3 rounded-2xl border border-zinc-700 p-4">
          <FileText className="shrink-0 text-violet-500" />
          <span className="min-w-0 flex-1 truncate">{file.name}</span>
          <button
            type="button"
            aria-label="Remove file"
            disabled={loading}
            onClick={() => setFile(null)}
            className="cursor-pointer text-red-400 disabled:opacity-50"
          >
            <Trash2 size={20} />
          </button>
        </div>
      )}

      <div className="mt-6 space-y-3">
        <input
          aria-label="Job title"
          placeholder="Job title (optional)"
          maxLength={120}
          value={job.title}
          onChange={(event) => setJob({ ...job, title: event.target.value })}
          className="w-full rounded-2xl border border-zinc-700 bg-transparent px-4 py-3"
        />
        <textarea
          aria-label="Job description"
          placeholder="Paste the job description to see how well you match (optional)"
          rows={6}
          maxLength={10000}
          value={job.description}
          onChange={(event) => setJob({ ...job, description: event.target.value })}
          className="w-full rounded-2xl border border-zinc-700 bg-transparent px-4 py-3"
        />
        {tooShort && (
          <p className="text-sm text-amber-400">
            Add {MIN_JOB_CHARS - length} more characters, or leave it empty.
          </p>
        )}
      </div>

      {message && (
        <p role="alert" className="mt-4 text-center text-red-400">
          {message}
        </p>
      )}

      <button
        type="button"
        disabled={!file || loading || tooShort}
        onClick={() => file && onAnalyze(file, job)}
        className="mt-6 flex w-full cursor-pointer items-center justify-center gap-2 rounded-2xl bg-violet-600 py-4 font-semibold hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading && <Loader2 className="animate-spin" />}
        {loading ? "Analyzing..." : "Analyze resume"}
      </button>
    </section>
  );
}
