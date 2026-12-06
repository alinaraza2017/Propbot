/** Project statuses of FR-9.6 with labels, badge colours and the moves of Figure 3.48. */

export const PROJECT_STATUSES = Object.freeze({
  active: { label: "Active", tone: "violet" },
  submitted: { label: "Submitted", tone: "blue" },
  won: { label: "Won", tone: "green" },
  lost: { label: "Lost", tone: "red" },
});

/** Statuses a project may move to from each status; the server enforces the same rule. */
export const NEXT_STATUSES = Object.freeze({
  active: ["submitted"],
  submitted: ["won", "lost"],
  won: [],
  lost: [],
});
