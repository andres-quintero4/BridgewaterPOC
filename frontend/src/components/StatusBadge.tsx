import { statusInfo } from "../status";

export function StatusBadge({ status }: { status: string }) {
  const { label, tone, icon } = statusInfo(status);
  return (
    <span className={`badge badge-${tone}${status === "processing" ? " pulse" : ""}`}>
      <span aria-hidden="true">{icon}</span> {label}
    </span>
  );
}
