import { ApiClient } from "@/api/ApiClient";

/** Project search, status and timeline endpoints (FR-9.3, FR-9.6, FR-15.6). */
export class ProjectApi extends ApiClient {
  /** Full-text vault search with filters `{ q, telecom_client, equipment_type, date_from, date_to, status }`. Implements FR-9.3. */
  search(criteria = {}) {
    return this._get("/projects", criteria);
  }

  /** Telecom clients and equipment types for the search filters. Implements FR-9.3. */
  filterOptions() {
    return this._get("/projects/filter-options");
  }

  /** One project. */
  get(projectId) {
    return this._get(`/projects/${projectId}`);
  }

  /** Sets the project status (active, submitted, won, lost). Implements FR-9.6. */
  setStatus(projectId, status) {
    return this._put(`/projects/${projectId}/status`, { status });
  }

  /** Audit events of the project, oldest first. Implements FR-15.6. */
  timeline(projectId) {
    return this._get(`/projects/${projectId}/timeline`);
  }
}
