import { useRef, useState } from "react";
import { uploadDocuments, DocumentSummary } from "../api";
import { validateFiles, MAX_FILES, MAX_MB } from "../validation";

const PARSERS = [
  { value: "pypdf", label: "PyPDF", hint: "Fast, plain text" },
  { value: "gemini", label: "Gemini", hint: "Markdown with structure" },
  { value: "openai", label: "GPT-5 Mini", hint: "Markdown with structure" },
];

export function UploadPanel({ onUploaded }: { onUploaded: (docs: DocumentSummary[]) => void }) {
  const [files, setFiles] = useState<File[]>([]);
  const [parser, setParser] = useState("pypdf");
  const [errors, setErrors] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [drag, setDrag] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  const pick = (list: FileList | File[]) => {
    const { valid, errors } = validateFiles([...files, ...Array.from(list)]);
    setFiles(valid);
    setErrors(errors);
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!files.length || busy) return;
    setBusy(true);
    setErrors([]);
    try {
      onUploaded(await uploadDocuments(files, parser));
      setFiles([]);
    } catch (err) {
      setErrors([err instanceof Error ? err.message : "Upload failed"]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card" onSubmit={submit} aria-label="Upload documents">
      <h2>Upload PDFs</h2>
      <div
        className={`dropzone${drag ? " drag" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files); }}
      >
        <button type="button" className="btn btn-secondary" onClick={() => input.current?.click()}>
          Choose PDF files
        </button>
        <p className="muted">or drop them here · up to {MAX_FILES} files, {MAX_MB} MB each</p>
        <input
          ref={input} type="file" accept="application/pdf,.pdf" multiple hidden
          aria-label="PDF files"
          onChange={(e) => { if (e.target.files) pick(e.target.files); e.target.value = ""; }}
        />
      </div>

      {files.length > 0 && (
        <ul className="files" aria-label="Selected files">
          {files.map((f, i) => (
            <li key={`${f.name}-${i}`}>
              <span className="truncate">{f.name}</span>
              <button type="button" className="icon-btn" aria-label={`Remove ${f.name}`}
                onClick={() => setFiles(files.filter((_, j) => j !== i))}>×</button>
            </li>
          ))}
        </ul>
      )}

      <fieldset className="parsers">
        <legend>Parser</legend>
        {PARSERS.map((p) => (
          <label key={p.value} className={parser === p.value ? "chip selected" : "chip"}>
            <input type="radio" name="parser" value={p.value} checked={parser === p.value}
              onChange={() => setParser(p.value)} />
            <span><strong>{p.label}</strong><small>{p.hint}</small></span>
          </label>
        ))}
      </fieldset>

      {errors.length > 0 && (
        <ul className="alert alert-danger" role="alert">
          {errors.map((m) => <li key={m}>{m}</li>)}
        </ul>
      )}

      <button className="btn btn-primary" type="submit" disabled={!files.length || busy}>
        {busy ? "Uploading…" : `Process ${files.length || ""} ${files.length === 1 ? "document" : "documents"}`}
      </button>
    </form>
  );
}
