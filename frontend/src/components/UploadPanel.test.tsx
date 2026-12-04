import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { UploadPanel } from "./UploadPanel";

const pdf = new File(["%PDF-1"], "a.pdf", { type: "application/pdf" });

afterEach(() => vi.restoreAllMocks());

test("submit is disabled until a file is chosen", () => {
  render(<UploadPanel onUploaded={() => {}} />);
  expect(screen.getByRole("button", { name: /process/i })).toBeDisabled();
});

test("rejects a non-PDF without sending any request", async () => {
  const fetchMock = vi.spyOn(globalThis, "fetch");
  render(<UploadPanel onUploaded={() => {}} />);
  await userEvent.upload(screen.getByLabelText("PDF files"), new File(["x"], "n.txt", { type: "text/plain" }), { applyAccept: false });
  expect(await screen.findByRole("alert")).toHaveTextContent("n.txt is not a PDF");
  expect(fetchMock).not.toHaveBeenCalled();
});

test("uploads the files with the chosen parser and reports the documents", async () => {
  const documents = [{ document_id: "d1", filename: "a.pdf", parser: "gemini", status: "queued" }];
  const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(JSON.stringify({ documents }), { status: 202 }),
  );
  const onUploaded = vi.fn();
  render(<UploadPanel onUploaded={onUploaded} />);
  await userEvent.upload(screen.getByLabelText("PDF files"), pdf);
  await userEvent.click(screen.getByRole("radio", { name: /gemini/i }));
  await userEvent.click(screen.getByRole("button", { name: /process/i }));
  await waitFor(() => expect(onUploaded).toHaveBeenCalledWith(documents));
  const [url, init] = fetchMock.mock.calls[0];
  expect(url).toBe("/api/v1/documents");
  const form = (init as RequestInit).body as FormData;
  expect(form.get("parser")).toBe("gemini");
  expect((form.get("files") as File).name).toBe("a.pdf");
});

test("shows the API error message when the upload fails", async () => {
  vi.spyOn(globalThis, "fetch").mockResolvedValue(
    new Response(JSON.stringify({ detail: "Unsupported parser: openai" }), { status: 400 }),
  );
  render(<UploadPanel onUploaded={() => {}} />);
  await userEvent.upload(screen.getByLabelText("PDF files"), pdf);
  await userEvent.click(screen.getByRole("button", { name: /process/i }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Unsupported parser: openai");
});
