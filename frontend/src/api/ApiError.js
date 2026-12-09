/**
 * Error raised by every API call, carrying the HTTP status and the server's `detail` message.
 * Screens show `message` to the user (red banner for blocking errors, Section 2.8.1).
 */
export class ApiError extends Error {
  /**
   * @param {string} message readable message for the user
   * @param {number} status HTTP status code, 0 when the server could not be reached
   */
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }

  /** @returns {boolean} true when the error is worth retrying (AI or storage service unavailable, REL-5) */
  get isRetryable() {
    return this.status === 0 || this.status === 503;
  }
}
