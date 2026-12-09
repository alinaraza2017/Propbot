/**
 * Compliance ratings with the fixed colour convention (green FC, amber PC, red NC) and text labels,
 * so a rating never relies on colour alone (FR-3.5, USE-2, USE-5).
 */
export const RATINGS = Object.freeze({
  FC: { label: "Fully Compliant", tone: "green" },
  PC: { label: "Partially Compliant", tone: "amber" },
  NC: { label: "Non-Compliant", tone: "red" },
});

/** Ratings in the order offered by the override dialog (W-15). */
export const RATING_CODES = Object.freeze(["FC", "PC", "NC"]);
