import { ApiClient } from "@/api/ApiClient";

/** RFP upload, parsing state, sections and closing date endpoints (Module 1). */
export class RfpApi extends ApiClient {
  /**
   * Creates a project by uploading its RFP; parsing continues on the server. Implements FR-1.1.
   * @param {{ project_name: string, telecom_client: string, file: File }} fields
   */
  upload(fields) {
    return this._postForm("/projects", fields);
  }

  /** Parsing state and results of the project's RFP (polled while parsing). Implements FR-1.7. */
  document(projectId) {
    return this._get(`/projects/${projectId}/rfp`);
  }

  /** Restarts parsing of a failed RFP. Implements FR-1.7, REL-5. */
  retry(projectId) {
    return this._post(`/projects/${projectId}/rfp/parsing`);
  }

  /** Classified sections with their entities. Implements FR-1.3, FR-1.4. */
  sections(projectId) {
    return this._get(`/projects/${projectId}/rfp/sections`);
  }

  /** Re-labels a section. Implements FR-1.8. */
  relabel(projectId, sectionId, category) {
    return this._put(`/projects/${projectId}/rfp/sections/${sectionId}/category`, { category });
  }

  /** Sets the bid closing date, given as local tender time "YYYY-MM-DDTHH:mm". Implements FR-1.9. */
  setClosingDate(projectId, closingDate) {
    return this._put(`/projects/${projectId}/closing-date`, { closing_date: closingDate });
  }
}
