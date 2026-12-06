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
 * Formats an ISO timestamp or date as a local date.
 * @param {string|null} value ISO 8601 date or timestamp
 * @returns {string} e.g. "20 Oct 2026", or an em dash when empty
 */
export function formatDate(value) {
  return value ? DATE.format(new Date(value)) : "—";
}
