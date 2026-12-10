/** Labels and badge tones of the bid task states (Figure 3.53, FR-17.3). */
export const TASK_STATUS = Object.freeze({
  pending: { label: "Pending", tone: "gray" },
  in_progress: { label: "In progress", tone: "blue" },
  complete: { label: "Complete", tone: "green" },
  overdue: { label: "Overdue", tone: "red" },
});

/** Statuses an engineer may choose next from each status (Overdue is set only by the daily check). */
export const NEXT_TASK_STATUSES = Object.freeze({
  pending: ["in_progress"],
  in_progress: ["complete"],
  overdue: ["complete"],
  complete: [],
});

/**
 * Value of a `datetime-local` input for an ISO timestamp, in the browser's time zone.
 * @param {string} isoValue ISO 8601 timestamp
 * @returns {string} "YYYY-MM-DDTHH:mm"
 */
export function toDateTimeInput(isoValue) {
  const moment = new Date(isoValue);
  const pad = (value) => String(value).padStart(2, "0");
  return `${moment.getFullYear()}-${pad(moment.getMonth() + 1)}-${pad(moment.getDate())}T${pad(moment.getHours())}:${pad(moment.getMinutes())}`;
}
