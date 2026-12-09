import { ApiClient } from "@/api/ApiClient";

/** Sign-in, activation and password reset endpoints (FR-13.2, FR-13.4, FR-13.6). */
export class AuthApi extends ApiClient {
  /** Signs in and returns `{ access_token, expires_at, user }`. Implements FR-13.4. */
  login(email, password) {
    return this._post("/auth/login", { email, password });
  }

  /** Returns the signed-in user with the permissions of their role. Implements FR-13.1. */
  me() {
    return this._get("/auth/me");
  }

  /** Requests a 1-hour reset link by email. Implements FR-13.6. */
  requestPasswordReset(email) {
    return this._post("/auth/forgot-password", { email });
  }

  /** Sets a new password from a reset link token. Implements FR-13.6. */
  resetPassword(token, password) {
    return this._post("/auth/reset-password", { token, password });
  }

  /** Returns who an invitation link is for. Implements FR-13.2. */
  invitation(token) {
    return this._post("/auth/invitation", { token });
  }

  /** Activates an invited account with its first password. Implements FR-13.2. */
  activate(token, password) {
    return this._post("/auth/activate", { token, password });
  }
}
