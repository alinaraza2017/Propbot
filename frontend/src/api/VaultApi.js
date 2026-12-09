import { ApiClient } from "@/api/ApiClient";

/** Project vault folder endpoints (FR-9.1, FR-9.2, FR-9.5). */
export class VaultApi extends ApiClient {
  /** Server path and the four folders with file counts. Implements FR-9.1. */
  overview(projectId) {
    return this._get(`/projects/${projectId}/vault`);
  }

  /** Files of one folder, newest first. Implements FR-9.1. */
  files(projectId, folder) {
    return this._get(`/projects/${projectId}/vault/${folder}`);
  }

  /** Downloads one stored file as a Blob. */
  download(projectId, folder, fileName) {
    return this._getBlob(`/projects/${projectId}/vault/${folder}/${encodeURIComponent(fileName)}`);
  }
}
