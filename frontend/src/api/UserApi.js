import { ApiClient } from "@/api/ApiClient";

/** User management endpoints of the Org Admin (FR-13.1, FR-13.2, FR-13.5). */
export class UserApi extends ApiClient {
  /** Lists the users of the organisation with status and last sign-in. */
  list() {
    return this._get("/users");
  }

  /** Invites a user by email with a 48-hour activation link. Implements FR-13.2. */
  invite({ name, email, role }) {
    return this._post("/users/invitations", { name, email, role });
  }

  /** Sends a new activation link and invalidates the old one. Implements FR-13.2. */
  resendInvitation(userId) {
    return this._post(`/users/${userId}/invitation`);
  }

  /** Deactivates a user and revokes their tokens. Implements FR-13.5. */
  deactivate(userId) {
    return this._post(`/users/${userId}/deactivation`);
  }
}
