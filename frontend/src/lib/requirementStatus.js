/** Registry states of Figure 3.50 with the labels of W-09 ("Needs review" = proposed). Implements FR-1.10. */
export const REQUIREMENT_STATUSES = Object.freeze({
  proposed: { label: "Needs review", tone: "amber" },
  accepted: { label: "Accepted", tone: "green" },
  merged: { label: "Merged", tone: "gray" },
  rejected: { label: "Rejected", tone: "red" },
});
