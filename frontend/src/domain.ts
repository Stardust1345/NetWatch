export type Status = "up" | "down";
export type TargetKind = "http" | "dns";

export interface CheckResult {
  checked_at: string;
  status: Status;
  duration_ms: number;
  details: Record<string, unknown>;
  error: string | null;
}

export interface Target {
  id: number;
  name: string;
  kind: TargetKind;
  address: string;
  record_type: "A" | "AAAA" | null;
  interval_seconds: number;
  timeout_seconds: number;
  latest_result: CheckResult | null;
}

export interface TargetSummary {
  up: number;
  down: number;
  unknown: number;
}

export function summarizeTargets(targets: Target[]): TargetSummary {
  return targets.reduce<TargetSummary>(
    (summary, target) => {
      const status = target.latest_result?.status;
      if (status === "up") summary.up += 1;
      else if (status === "down") summary.down += 1;
      else summary.unknown += 1;
      return summary;
    },
    { up: 0, down: 0, unknown: 0 },
  );
}

export function formatLatency(value: number | undefined): string {
  if (value === undefined || !Number.isFinite(value)) return "—";
  return value < 1000
    ? `${Math.round(value)} ms`
    : `${(value / 1000).toFixed(2)} s`;
}

export function formatRelativeTime(value: string | undefined): string {
  if (!value) return "No checks yet";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Time unavailable";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}
