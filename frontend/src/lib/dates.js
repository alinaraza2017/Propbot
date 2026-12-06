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
