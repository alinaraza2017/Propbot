import { Bell } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";
import { usePolling } from "@/hooks/usePolling";

const REFRESH_MS = 60_000;

/** Top-bar bell with the unread alert count, refreshed on navigation and every minute (FR-17.4). */
export function AlertBell() {
  const { api } = useAuth();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);

  const refresh = useCallback(async () => {
    try {
      setUnreadCount((await api.notifications.list()).unread_count);
    } catch {
      // The badge is a convenience; the alert center shows the error if the server is unreachable.
    }
  }, [api]);

  useEffect(() => {
    refresh();
  }, [refresh, location.pathname]);
  usePolling(refresh, true, REFRESH_MS);

  return (
    <Link
      to="/notifications"
      className="relative rounded-md p-2 text-muted-foreground hover:bg-accent"
      aria-label={`Notifications, ${unreadCount} unread`}
      title="Notifications"
    >
      <Bell className="h-5 w-5" aria-hidden="true" />
      {unreadCount > 0 && (
        <span className="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[11px] font-bold text-white">
          {unreadCount}
        </span>
      )}
    </Link>
  );
}
