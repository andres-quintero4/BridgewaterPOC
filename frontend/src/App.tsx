import { useEffect, useState } from "react";
import { DocumentSummary } from "./api";
import { addToHistory, loadHistory, removeFromHistory } from "./storage";
import { useDocuments } from "./useDocuments";
import { UploadPanel } from "./components/UploadPanel";
import { HistoryList } from "./components/HistoryList";
import { DocumentDetail } from "./components/DocumentDetail";

const idFromHash = () => /^#\/doc\/([\w-]+)$/.exec(window.location.hash)?.[1] ?? null;

export default function App() {
  const [history, setHistory] = useState(loadHistory);
  const [selected, setSelected] = useState(idFromHash);
  const { docs, offline } = useDocuments(history);

  useEffect(() => {
    const onHash = () => setSelected(idFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const uploaded = (items: DocumentSummary[]) => {
    addToHistory(items.map((d) => ({
      id: d.document_id, filename: d.filename, parser: d.parser, uploadedAt: new Date().toISOString(),
    })));
    setHistory(loadHistory());
    if (items.length === 1) window.location.hash = `#/doc/${items[0].document_id}`;
  };

  const remove = (id: string) => {
    removeFromHistory(id);
    setHistory(loadHistory());
    if (selected === id) window.location.hash = "#/";
  };

  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="topbar">
        <a href="#/" className="brand">📄 Document Processor</a>
      </header>
      {offline && <div className="banner" role="status">Can’t reach the server. Retrying…</div>}
      <main id="main" className={selected ? "layout has-detail" : "layout"}>
        <div className="side">
          <UploadPanel onUploaded={uploaded} />
          <HistoryList history={history} docs={docs} selected={selected} onRemove={remove} />
        </div>
        <div className="content">
          {selected ? (
            <>
              <a className="back" href="#/">‹ All documents</a>
              <DocumentDetail doc={docs[selected]} />
            </>
          ) : (
            <section className="card hero">
              <h2>Turn PDFs into searchable text and summaries</h2>
              <p className="muted">Upload one or more PDFs, pick a parser, and follow progress live. Select a document to read its pages and summary.</p>
            </section>
          )}
        </div>
      </main>
    </>
  );
}
