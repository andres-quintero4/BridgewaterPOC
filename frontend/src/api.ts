export type Page = { page_number: number; content: string; format: string };
export type DocumentSummary = { document_id: string; filename: string; parser: string; status: string };
export type DocumentDetail = DocumentSummary & {
  created_at: string;
  completed_at: string | null;
  pages: Page[] | null;
  summary: string | null;
  error: string | null;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function fail(res: Response): Promise<never> {
  let detail = `Request failed (${res.status})`;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
  } catch {
    /* keep the generic message */
  }
  throw new ApiError(detail, res.status);
}

export async function uploadDocuments(files: File[], parser: string): Promise<DocumentSummary[]> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  form.append("parser", parser);
  const res = await fetch("/api/v1/documents", { method: "POST", body: form });
  if (!res.ok) return fail(res);
  return (await res.json()).documents;
}

export async function getDocument(id: string): Promise<DocumentDetail> {
  const res = await fetch(`/api/v1/documents/${id}`);
  if (!res.ok) return fail(res);
  return res.json();
}
