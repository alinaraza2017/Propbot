import { ApiClient } from "@/api/ApiClient";

/** Audit log endpoints (FR-15.3, FR-15.5, FR-15.6). */
export class AuditApi extends ApiClient {
  /** Returns one page `{ items, total, offset, limit }` of the filtered log. Implements FR-15.3. */
  filter(criteria, offset, limit) {
    return this._get("/audit-logs", { ...criteria, offset, limit });
  }

  /** Returns the action types present in the log. Implements FR-15.3. */
  actionTypes() {
    return this._get("/audit-logs/action-types");
  }

  /** Downloads the filtered log as a CSV Blob. Implements FR-15.5. */
  exportCsv(criteria) {
    return this._getBlob("/audit-logs/export.csv", criteria);
  }
}
