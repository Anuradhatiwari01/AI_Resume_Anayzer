import { FileText, Loader2, Trash2, UploadCloud } from "lucide-react";
import { useState } from "react";
import { useDropzone } from "react-dropzone";

import type { Job } from "../../api/client";
import { ACCEPTED_TYPES, MIN_JOB_CHARS, validateFile } from "./validateFile";

type Props = {
  loading: boolean;
  error: string | null;
  onAnalyze: (file: File, job: Job) => void;
  onFileChange: () => void;
};

export default function UploadPanel({ loading, error, onAnalyze, onFileChange }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [job, setJob] = useState<Job>({ title: "", description: "" });
  const length = job.description.trim().length;
  const tooShort = length > 0 && length < MIN_JOB_CHARS;

  const { getRootProps, getInputProps, isDragActive, rootRef } = useDropzone({
    accept: ACCEPTED_TYPES,
    multiple: false,
    disabled: loading,
    onDrop: (accepted, rejected) => {
      const next = accepted[0] ?? rejected[0]?.file;
      if (!next) return;
      const problem = validateFile(next);
      setFileError(problem);
      setFile(problem ? null : next);
      onFileChange();
    },
  });

  function removeFile() {
    setFile(null);
    onFileChange();
    rootRef.current?.focus();
  }

  const message = fileError ?? error;

  return (
    <section className="mx-auto max-w-2xl">
      {/* Outside the drop zone: one control must not sit inside another. */}
      <input {...getInputProps({ "aria-label": "Resume file" })} />
      <div
        {...getRootProps({ role: "button", "aria-disabled": loading })}
        className={`cursor-pointer rounded-3xl border-2 border-dashed p-6 text-center transition sm:p-10 ${
          isDragActive ? "border-violet-500 bg-violet-500/10" : "border-zinc-500"
        }`}
      >
        <UploadCloud aria-hidden size={48} className="mx-auto mb-4 text-violet-500" />
        <p className="text-lg font-semibold">Drop a file or click to choose</p>
        <p className="mt-2 text-zinc-400">PDF or DOCX, up to 5 MB. English text, not a scan.</p>
      </div>

      {file && (
        <div className="mt-6 flex items-center gap-3 rounded-2xl border border-zinc-700 p-4">
          <FileText aria-hidden className="shrink-0 text-violet-500" />
          <span className="min-w-0 flex-1 truncate">{file.name}</span>
          <button
            type="button"
            aria-label="Remove file"
            disabled={loading}
            onClick={removeFile}
            className="cursor-pointer rounded-lg p-2 text-red-400 disabled:opacity-50"
          >
            <Trash2 aria-hidden size={20} />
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
          className="w-full rounded-2xl border border-zinc-500 bg-transparent px-4 py-3 placeholder:text-zinc-400"
        />
        <textarea
          aria-label="Job description"
          aria-invalid={tooShort}
          aria-describedby={tooShort ? "job-too-short" : undefined}
          placeholder="Paste the job description to see how well you match (optional)"
          rows={6}
          maxLength={10000}
          value={job.description}
          onChange={(event) => setJob({ ...job, description: event.target.value })}
          className="w-full rounded-2xl border border-zinc-500 bg-transparent px-4 py-3 placeholder:text-zinc-400"
        />
        {tooShort && (
          <p id="job-too-short" className="text-sm text-amber-400">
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
        {loading && <Loader2 aria-hidden className="animate-spin" />}
        {loading ? "Analyzing..." : "Analyze resume"}
      </button>
      <p role="status" className="mt-3 text-center text-sm text-zinc-400">
        {loading ? "This can take up to 30 seconds." : ""}
      </p>
      <p className="text-center text-sm text-zinc-400">
        Text from your resume and the job goes to Groq, an AI service, after email, phone, links and
        name are removed where found. Groq does not train on it but may log it for up to 30 days.
        Reports quote some resume lines and are deleted after 30 days.
      </p>
    </section>
  );
}
