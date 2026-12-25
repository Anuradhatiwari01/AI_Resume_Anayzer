export const MAX_BYTES = 5 * 1024 * 1024;
export const MIN_JOB_CHARS = 100;

export const ACCEPTED_TYPES = {
  "application/pdf": [".pdf"],
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
};

/** Returns why the file cannot be used, or null. The server checks again. */
export function validateFile(file: File): string | null {
  if (!/\.(pdf|docx)$/i.test(file.name)) return "Only PDF and DOCX files are supported.";
  if (file.size > MAX_BYTES) return "The file is larger than 5 MB.";
  return null;
}
