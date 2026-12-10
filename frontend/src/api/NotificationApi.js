import { ApiClient } from "@/api/ApiClient";

/** In-app alert center of the signed-in user (W-46). */
export class NotificationApi extends ApiClient {
  /** Latest alerts and the unread count. Implements FR-17.4. */
  list() {
    return this._get("/notifications");
  }

  /** Marks one alert read; returns the updated list. Implements FR-17.4. */
  markRead(notificationId) {
    return this._put(`/notifications/${notificationId}/read`);
  }
}
