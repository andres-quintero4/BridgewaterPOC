import { loadHistory, addToHistory, removeFromHistory } from "./storage";

beforeEach(() => localStorage.clear());

const entry = (id: string) => ({ id, filename: `${id}.pdf`, parser: "pypdf", uploadedAt: "2026-01-01T00:00:00Z" });

test("starts empty", () => expect(loadHistory()).toEqual([]));

test("adds newest first and persists", () => {
  addToHistory([entry("a")]);
  addToHistory([entry("b")]);
  expect(loadHistory().map((e) => e.id)).toEqual(["b", "a"]);
});

test("does not duplicate an id", () => {
  addToHistory([entry("a")]);
  addToHistory([entry("a")]);
  expect(loadHistory()).toHaveLength(1);
});

test("removes an entry", () => {
  addToHistory([entry("a"), entry("b")]);
  removeFromHistory("a");
  expect(loadHistory().map((e) => e.id)).toEqual(["b"]);
});

test("ignores corrupted storage", () => {
  localStorage.setItem("docproc.history", "{not json");
  expect(loadHistory()).toEqual([]);
});
