import { statusInfo, isTerminal } from "./status";

test("maps each API status to a label and tone", () => {
  expect(statusInfo("queued").label).toBe("Queued");
  expect(statusInfo("processing").label).toBe("Processing");
  expect(statusInfo("completed").tone).toBe("success");
  expect(statusInfo("failed").tone).toBe("danger");
});

test("unknown statuses fall back safely", () => {
  expect(statusInfo("weird").label).toBe("weird");
});

test("only completed and failed are terminal", () => {
  expect(isTerminal("completed")).toBe(true);
  expect(isTerminal("failed")).toBe(true);
  expect(isTerminal("queued")).toBe(false);
  expect(isTerminal("processing")).toBe(false);
});
