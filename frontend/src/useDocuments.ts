import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, DocumentDetail, getDocument } from "./api";
import { HistoryEntry } from "./storage";
import { isTerminal } from "./status";

export type DocState = DocumentDetail | "expired";

const POLL_MS = 2000;
const MAX_BACKOFF_MS = 15000;

// Polls every unfinished document; stops on completed/failed, backs off while the API is unreachable.
export function useDocuments(history: HistoryEntry[]) {
  const [docs, setDocs] = useState<Record<string, DocState>>({});
  const [offline, setOffline] = useState(false);
  const docsRef = useRef(docs);
  docsRef.current = docs;
  const ids = history.map((h) => h.id).join(",");

  const refresh = useCallback(async (id: string) => {
    try {
      const doc = await getDocument(id);
      setDocs((d) => ({ ...d, [id]: doc }));
      return true;
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) {
        setDocs((d) => ({ ...d, [id]: "expired" }));
        return true;
      }
      return false;
    }
  }, []);

  useEffect(() => {
    let stopped = false;
    let delay = POLL_MS;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      const pending = ids.split(",").filter(Boolean).filter((id) => {
        const d = docsRef.current[id];
        return !d || (d !== "expired" && !isTerminal(d.status));
      });
      const results = await Promise.all(pending.map(refresh));
      if (stopped) return;
      const failed = results.some((ok) => !ok);
      setOffline(failed);
      delay = failed ? Math.min(delay * 2, MAX_BACKOFF_MS) : POLL_MS;
      timer = setTimeout(tick, delay);
    };
    tick();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [ids, refresh]);

  return { docs, offline };
}
