export type Tone = "neutral" | "info" | "success" | "danger";

const INFO: Record<string, { label: string; tone: Tone; icon: string }> = {
  queued: { label: "Queued", tone: "neutral", icon: "◔" },
  processing: { label: "Processing", tone: "info", icon: "◐" },
  completed: { label: "Completed", tone: "success", icon: "✓" },
  failed: { label: "Failed", tone: "danger", icon: "!" },
};

export const statusInfo = (status: string) =>
  INFO[status] ?? { label: status, tone: "neutral" as Tone, icon: "•" };

export const isTerminal = (status: string) => status === "completed" || status === "failed";
