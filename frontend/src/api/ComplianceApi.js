import { ApiClient } from "@/api/ApiClient";

/** Compliance matrix endpoints; every change returns the whole matrix (Module 3). */
export class ComplianceApi extends ApiClient {
  /** Models, specifications and the rated matrix. Implements FR-3.4, FR-3.8. */
  get(projectId) {
    return this._get(`/projects/${projectId}/compliance`);
  }

  /** Adds a proposed model ({ vendor, model_number, category }). Implements FR-3.1, FR-3.8. */
  addModel(projectId, model) {
    return this._post(`/projects/${projectId}/compliance/models`, model);
  }

  /** Takes a model out of the comparison. Implements FR-3.8. */
  removeModel(projectId, modelId) {
    return this._delete(`/projects/${projectId}/compliance/models/${modelId}`);
  }

  /** Uploads an OEM datasheet PDF and extracts its parameters. Implements FR-3.2. */
  uploadDatasheet(projectId, modelId, file) {
    return this._postForm(`/projects/${projectId}/compliance/models/${modelId}/datasheet`, { file });
  }

  /** Corrects an extracted parameter value. Implements FR-3.2. */
  updateParameter(projectId, modelId, parameterKey, value, unit) {
    return this._put(
      `/projects/${projectId}/compliance/models/${modelId}/parameters/${encodeURIComponent(parameterKey)}`,
      { value, unit: unit || null },
    );
  }

  /** Confirms the given parameters, or all of them when `parameterKeys` is null. Implements FR-3.2. */
  confirm(projectId, modelId, parameterKeys) {
    return this._post(`/projects/${projectId}/compliance/models/${modelId}/confirmation`, {
      parameter_keys: parameterKeys,
    });
  }

  /** Runs the compliance check. Implements FR-3.3, FR-3.9. */
  run(projectId) {
    return this._post(`/projects/${projectId}/compliance/runs`);
  }

  /** Overrides a rating with a justification note. Implements FR-3.6. */
  override(projectId, rowId, rating, justification) {
    return this._put(`/projects/${projectId}/compliance/rows/${rowId}/rating`, { rating, justification });
  }

  /** Exports the matrix as .xlsx into /Approved and returns { folder, file_name }. Implements FR-3.7. */
  export(projectId) {
    return this._post(`/projects/${projectId}/compliance/export`);
  }
}
