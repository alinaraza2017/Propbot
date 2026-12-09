/** The five fixed roles (FR-13.1) with their display labels and badge colours. */

export const ROLE_LABELS = Object.freeze({
  super_admin: "Super Admin",
  org_admin: "Org Admin",
  presales_engineer: "Presales Engineer",
  reviewer: "Reviewer",
  read_only: "Read-only",
});

export const ROLE_BADGE_TONES = Object.freeze({
  super_admin: "rose",
  org_admin: "violet",
  presales_engineer: "blue",
  reviewer: "amber",
  read_only: "gray",
});

/** Roles an Org Admin may give when inviting (Super Admin is platform-only, FR-13.1). */
export const INVITABLE_ROLES = Object.freeze(["org_admin", "presales_engineer", "reviewer", "read_only"]);
