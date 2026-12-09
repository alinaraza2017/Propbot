/** Date arithmetic for closing-date countdowns (W-05). */

const DAY_MS = 24 * 60 * 60 * 1000;

/**
 * Whole days from now until `value`; negative once the date has passed.
 * @param {string} value ISO timestamp
 * @returns {number} days left
 */
export function daysUntil(value) {
  return Math.ceil((new Date(value).getTime() - Date.now()) / DAY_MS);
}

/**
 * Splits an ISO timestamp into the "YYYY-MM-DD" date and "HH:mm" time shown in `timeZone`
 * (the tender's local time zone, e.g. Asia/Karachi).
 */
export function localDateAndTime(isoValue, timeZone) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-CA", {
      timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(new Date(isoValue))
      .map((part) => [part.type, part.value]),
  );
  return { date: `${parts.year}-${parts.month}-${parts.day}`, time: `${parts.hour}:${parts.minute}` };
}
