import { ApiClient } from "@/api/ApiClient";

/** Submission checklist endpoints; every call returns the checklist with its live counters (FR-2.5). */
export class ChecklistApi extends ApiClient {
  /** The project's checklist and counters. Implements FR-2.1, FR-2.5. */
  get(projectId) {
    return this._get(`/projects/${projectId}/checklist`);
  }

  /** Generates the checklist from the parsed RFP. Implements FR-2.1-FR-2.4. */
  generate(projectId) {
    return this._post(`/projects/${projectId}/checklist`);
  }

  /** Adds an item the AI did not detect. Implements FR-2.7. */
  addCustom(projectId, item) {
    return this._post(`/projects/${projectId}/checklist/items`, item);
  }

  /** Changes an item between mandatory and optional. Implements FR-2.2. */
  setMandatory(projectId, itemId, isMandatory) {
    return this._put(`/projects/${projectId}/checklist/items/${itemId}/mandatory`, {
      is_mandatory: isMandatory,
    });
  }

  /** Ticks an item off in one click, optionally attaching its file. Implements FR-2.5. */
  collect(projectId, itemId, file) {
    return this._postForm(`/projects/${projectId}/checklist/items/${itemId}/collection`, { file });
  }
}
