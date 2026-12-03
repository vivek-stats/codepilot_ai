// CodePilot AI UI Styling & Badge Formatters

export function statusBadgeClass(status?: string): string {
  switch (status) {
    case "passed":
    case "accepted":
      return "badge-passed";
    case "failed":
      return "badge-failed";
    case "repairing":
      return "badge-repairing";
    case "running":
    case "generating":
    case "validating":
      return "badge-running";
    case "compile_error":
      return "badge-compile_error";
    case "runtime_error":
      return "badge-runtime_error";
    case "timeout":
      return "badge-timeout";
    case "skipped":
      return "badge-skipped";
    default:
      return "pill";
  }
}

export function githubBadgeClass(status?: string): string {
  switch (status) {
    case "synced":
      return "badge-synced";
    case "syncing":
      return "badge-syncing";
    case "failed":
      return "badge-failed";
    case "rate_limited":
      return "badge-compile_error";
    case "conflict":
      return "badge-runtime_error";
    case "skipped":
      return "badge-skipped";
    default:
      return "pill";
  }
}

export function leetcodeBadgeClass(verdict?: string): string {
  switch (verdict) {
    case "accepted":
      return "badge-accepted";
    case "submitting":
    case "pending_verdict":
      return "badge-syncing";
    case "wrong_answer":
    case "compile_error":
    case "runtime_error":
    case "time_limit_exceeded":
    case "memory_limit_exceeded":
    case "session_expired":
    case "failed":
      return "badge-failed";
    case "rejected":
      return "badge-compile_error";
    case "not_submitted":
    case "skipped":
    default:
      return "badge-skipped";
  }
}

export function topicStatusBadge(status?: string): string {
  switch (status) {
    case "mastered":
      return "badge-mastered";
    case "needs_focus":
      return "badge-focus";
    case "practicing":
      return "badge-synced";
    default:
      return "pill";
  }
}

export function priorityBadgeClass(priority?: string): string {
  switch (priority) {
    case "high":
      return "badge-priority-high";
    case "medium":
      return "badge-priority-medium";
    case "low":
      return "badge-priority-low";
    default:
      return "pill";
  }
}

export function formatDuration(ms?: number): string {
  if (ms === undefined || ms === null) return "—";
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(2)}s`;
}

export function formatTimestamp(isoString?: string | null): string {
  if (!isoString) return "—";
  try {
    const d = new Date(isoString);
    return d.toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  } catch {
    return isoString;
  }
}
