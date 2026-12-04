import { DocState } from "../useDocuments";
import { HistoryEntry } from "../storage";
import { StatusBadge } from "./StatusBadge";

export function HistoryList(props: {
  history: HistoryEntry[];
  docs: Record<string, DocState>;
  selected: string | null;
  onRemove: (id: string) => void;
}) {
  const { history, docs, selected, onRemove } = props;
  if (!history.length)
    return (
      <section className="card empty">
        <h2>Your documents</h2>
        <p className="muted">Nothing here yet. Upload a PDF to see its status and results.</p>
      </section>
    );
  return (
    <section className="card" aria-label="Your documents">
      <h2>Your documents</h2>
      <ul className="history">
        {history.map((h) => {
          const d = docs[h.id];
          return (
            <li key={h.id} className={selected === h.id ? "active" : ""}>
              <a href={`#/doc/${h.id}`} aria-current={selected === h.id ? "page" : undefined}>
                <span className="truncate name">{h.filename}</span>
                <span className="meta">
                  {d === "expired" ? <span className="badge badge-neutral">Expired</span>
                    : d ? <StatusBadge status={d.status} /> : <span className="badge badge-neutral">Loading…</span>}
                  <span className="muted">{h.parser}</span>
                </span>
              </a>
              <button className="icon-btn" aria-label={`Remove ${h.filename} from list`}
                onClick={() => onRemove(h.id)}>×</button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
