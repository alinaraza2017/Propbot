/** Display formatting shared by every screen (USE-1: one consistent presentation). */

const DATE_TIME = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short" });
const DATE = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium" });

/**
 * Formats an ISO timestamp as a local date and time.
 * @param {string|null} value ISO 8601 timestamp
 * @returns {string} e.g. "20 Oct 2026, 11:58", or an em dash when empty
 */
export function formatDateTime(value) {
  return value ? DATE_TIME.format(new Date(value)) : "—";
}

/**
 * Formats an ISO timestamp as date and time in a named time zone (bid closing dates are shown in
 * the tender's local time, e.g. Asia/Karachi).
 * @param {string} value ISO 8601 timestamp
 * @param {string} timeZone IANA time zone name
 * @returns {string} e.g. "28 Nov 2026, 17:00"
 */
export function formatDateTimeIn(value, timeZone) {
  return new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone }).format(
    new Date(value),
  );
}

/**
 * Formats an ISO timestamp or date as a local date.
 * @param {string|null} value ISO 8601 date or timestamp
 * @returns {string} e.g. "20 Oct 2026", or an em dash when empty
 */
export function formatDate(value) {
  return value ? DATE.format(new Date(value)) : "—";
}

/**
 * Formats a byte count for file lists.
 * @param {number} bytes size in bytes
 * @returns {string} e.g. "2.4 MB"
 */
export function formatFileSize(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
