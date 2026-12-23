import type { Status } from "./types";

const number = new Intl.NumberFormat("en-AU");
const compact = new Intl.NumberFormat("en-AU", { notation: "compact", maximumFractionDigits: 1 });
const dateTime = new Intl.DateTimeFormat("en-AU", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

export const num = (n: number | null | undefined) => number.format(n ?? 0);
export const short = (n: number | null | undefined) => compact.format(n ?? 0);
export const when = (iso: string | null | undefined) => (iso ? dateTime.format(new Date(iso)) : "Not yet");
export const percent = (n: number | null | undefined) => (n == null ? "No data yet" : `${Math.round(n * 100)}%`);

export function usd(value: number | string | null | undefined, unpriced = 0): string {
  if (value == null) return unpriced ? "Price not set" : "US$0";
  const n = Number(value);
  return `US$${n.toFixed(n > 0 && n < 1 ? 4 : 2)}${unpriced ? "+" : ""}`;
}

export function duration(seconds: number | null | undefined): string {
  if (seconds == null) return "No data yet";
  if (seconds < 1) return "Under 1 sec";
  return seconds < 90 ? `${Math.round(seconds)} sec` : `${Math.round(seconds / 60)} min`;
}

export const STATUS: Record<Status, { label: string; tone: "plain" | "blue" | "amber" | "red" | "green" }> = {
  blocked: { label: "Waiting on another task", tone: "plain" },
  awaiting_start: { label: "Approve to start", tone: "amber" },
  queued: { label: "Queued", tone: "plain" },
  running: { label: "Working", tone: "blue" },
  waiting_on_subtasks: { label: "With the team", tone: "blue" },
  awaiting_review: { label: "Ready to review", tone: "amber" },
  completed: { label: "Completed", tone: "green" },
  failed: { label: "Failed", tone: "red" },
  cancelled: { label: "Cancelled", tone: "plain" },
};

export const PRIORITY: Record<number, string> = { 1: "Urgent", 2: "Normal", 3: "Low" };

/** "task.start_approved" becomes "Task start approved". */
export function actionLabel(action: string): string {
  const words = action.replace(/[._]/g, " ");
  return words[0].toUpperCase() + words.slice(1);
}
