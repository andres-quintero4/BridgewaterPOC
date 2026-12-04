import { useState } from "react";
import Markdown from "react-markdown";
import { DocState } from "../useDocuments";
import { StatusBadge } from "./StatusBadge";

export function DocumentDetail({ doc }: { doc: DocState | undefined }) {
  const [tab, setTab] = useState<"summary" | "pages">("summary");
  const [pageIdx, setPageIdx] = useState(0);
  const [copied, setCopied] = useState(false);

  if (!doc) return <section className="card" aria-busy="true"><div className="skeleton" /><div className="skeleton" /></section>;
  if (doc === "expired")
    return (
      <section className="card">
        <h2>Result expired</h2>
        <p className="muted">Results are kept for 24 hours. Upload the file again to reprocess it.</p>
      </section>
    );

  const page = doc.pages?.[Math.min(pageIdx, (doc.pages?.length ?? 1) - 1)];
  const copy = async (text: string) => {
    await navigator.clipboard?.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <section className="card detail" aria-label={`Details for ${doc.filename}`}>
      <header className="detail-head">
        <h2 className="truncate">{doc.filename}</h2>
        <div aria-live="polite"><StatusBadge status={doc.status} /></div>
      </header>
      <p className="muted">Parser: {doc.parser}</p>

      {(doc.status === "queued" || doc.status === "processing") && (
        <p className="alert alert-info" role="status">
          {doc.status === "queued" ? "Waiting for a worker…" : "Reading and summarizing your document…"} This page updates by itself.
        </p>
      )}
      {doc.status === "failed" && (
        <p className="alert alert-danger" role="alert">{doc.error ?? "Processing failed."} Upload the file again to retry.</p>
      )}

      {doc.status === "completed" && (
        <>
          <div role="tablist" className="tabs">
            {(["summary", "pages"] as const).map((t) => (
              <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "tab on" : "tab"}
                onClick={() => setTab(t)}>
                {t === "summary" ? "Summary" : `Pages (${doc.pages?.length ?? 0})`}
              </button>
            ))}
          </div>
          {tab === "summary" ? (
            <article className="prose">
              <button className="btn btn-secondary small" onClick={() => copy(doc.summary ?? "")}>
                {copied ? "Copied" : "Copy"}
              </button>
              {(doc.summary ?? "").split("\n\n").map((p, i) => <p key={i}>{p}</p>)}
            </article>
          ) : page ? (
            <div>
              <div className="pager">
                <button className="btn btn-secondary small" disabled={pageIdx === 0} onClick={() => setPageIdx(pageIdx - 1)}>‹ Prev</button>
                <span>Page {page.page_number} of {doc.pages?.length}</span>
                <button className="btn btn-secondary small" disabled={pageIdx >= (doc.pages?.length ?? 1) - 1} onClick={() => setPageIdx(pageIdx + 1)}>Next ›</button>
                <button className="btn btn-secondary small" onClick={() => copy(page.content)}>{copied ? "Copied" : "Copy"}</button>
              </div>
              {page.format === "markdown"
                ? <article className="prose"><Markdown>{page.content}</Markdown></article>
                : <pre className="plain">{page.content}</pre>}
            </div>
          ) : <p className="muted">No text was extracted.</p>}
        </>
      )}
    </section>
  );
}
