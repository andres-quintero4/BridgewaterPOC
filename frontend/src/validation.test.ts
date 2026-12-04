import { validateFiles, MAX_FILES, MAX_MB } from "./validation";

const pdf = (name = "a.pdf", size = 1000) =>
  new File([new Uint8Array(size)], name, { type: "application/pdf" });

test("accepts PDFs within the limits", () => {
  expect(validateFiles([pdf()])).toEqual({ valid: [expect.any(File)], errors: [] });
});

test("rejects non-PDF files with a clear message", () => {
  const r = validateFiles([new File(["x"], "notes.txt", { type: "text/plain" })]);
  expect(r.valid).toHaveLength(0);
  expect(r.errors[0]).toContain("notes.txt");
  expect(r.errors[0]).toContain("PDF");
});

test("accepts a .pdf name even when the browser gives no MIME type", () => {
  expect(validateFiles([new File(["x"], "b.PDF", { type: "" })]).valid).toHaveLength(1);
});

test("rejects files over the size limit", () => {
  const r = validateFiles([pdf("big.pdf", MAX_MB * 1024 * 1024 + 1)]);
  expect(r.valid).toHaveLength(0);
  expect(r.errors[0]).toContain("big.pdf");
});

test("rejects empty files", () => {
  expect(validateFiles([pdf("e.pdf", 0)]).valid).toHaveLength(0);
});

test("limits the number of files per upload", () => {
  const files = Array.from({ length: MAX_FILES + 1 }, (_, i) => pdf(`f${i}.pdf`));
  const r = validateFiles(files);
  expect(r.valid).toHaveLength(MAX_FILES);
  expect(r.errors.join(" ")).toContain(String(MAX_FILES));
});
