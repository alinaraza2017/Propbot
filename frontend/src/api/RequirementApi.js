import { ApiClient } from "@/api/ApiClient";

/** Requirement registry endpoints; every change returns the updated registry (FR-1.10). */
export class RequirementApi extends ApiClient {
  /** The project's requirements. Implements FR-1.10. */
  list(projectId) {
    return this._get(`/projects/${projectId}/requirements`);
  }

  /** Accepts or rejects a proposed requirement (`accepted` | `rejected`). Implements FR-1.10. */
  decide(projectId, requirementId, status) {
    return this._put(`/projects/${projectId}/requirements/${requirementId}/status`, { status });
  }

  /** Corrects the text of a proposed requirement. Implements FR-1.10. */
  edit(projectId, requirementId, text) {
    return this._put(`/projects/${projectId}/requirements/${requirementId}/text`, { text });
  }

  /** Merges the selected requirements into the one with the lowest ID. Implements FR-1.10. */
  merge(projectId, requirementIds) {
    return this._post(`/projects/${projectId}/requirements/merge`, { requirement_ids: requirementIds });
  }
}
