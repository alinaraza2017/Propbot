import { ApiClient } from "@/api/ApiClient";

/** Company workspace endpoints of the Super Admin (FR-12.1–FR-12.3). */
export class OrganisationApi extends ApiClient {
  /** Lists every organisation with its active user count. Implements FR-12.3. */
  list() {
    return this._get("/organisations");
  }

  /** Creates a workspace with an optional logo and invites its first Org Admin. Implements FR-12.1. */
  create({ name, adminName, adminEmail, logo }) {
    return this._postForm("/organisations", { name, admin_name: adminName, admin_email: adminEmail, logo });
  }

  /** Downloads an organisation's logo as a Blob. */
  logo(orgId) {
    return this._getBlob(`/organisations/${orgId}/logo`);
  }
}
