// Mirrors the API limits (MAX_UPLOAD_MB, MAX_FILES_PER_REQUEST) so users get instant feedback.
export const MAX_MB = 10;
export const MAX_FILES = 10;

const isPdf = (f: File) => f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf");

export function validateFiles(files: File[]): { valid: File[]; errors: string[] } {
  const errors: string[] = [];
  const valid: File[] = [];
  for (const f of files) {
    if (!isPdf(f)) errors.push(`${f.name} is not a PDF.`);
    else if (f.size === 0) errors.push(`${f.name} is empty.`);
    else if (f.size > MAX_MB * 1024 * 1024) errors.push(`${f.name} is larger than ${MAX_MB} MB.`);
    else valid.push(f);
  }
  if (valid.length > MAX_FILES) {
    errors.push(`Only ${MAX_FILES} files can be uploaded at once; the rest were skipped.`);
    valid.length = MAX_FILES;
  }
  return { valid, errors };
}
