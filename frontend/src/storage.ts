// The API has no "list documents" endpoint, so the browser remembers the ids it uploaded.
export type HistoryEntry = { id: string; filename: string; parser: string; uploadedAt: string };

const KEY = "docproc.history";

export function loadHistory(): HistoryEntry[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? "[]");
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

const save = (entries: HistoryEntry[]) => localStorage.setItem(KEY, JSON.stringify(entries));

export function addToHistory(entries: HistoryEntry[]): void {
  const current = loadHistory();
  const fresh = entries.filter((e) => !current.some((c) => c.id === e.id));
  save([...fresh.reverse(), ...current]);
}

export function removeFromHistory(id: string): void {
  save(loadHistory().filter((e) => e.id !== id));
}
