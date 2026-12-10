import { Bell } from "lucide-react";
import { useCallback } from "react";
import { useNavigate } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { ALERT_EVENTS } from "@/lib/alertEvents";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";

/**
 * W-46 Notifications & Alerts Center: the user's in-app task alerts (assignment, due soon, overdue).
 * Opening an alert marks it read and shows the linked task list. Web only (decision I83). Implements FR-17.4.
 */
export function NotificationsPage() {
  const { api } = useAuth();
  const navigate = useNavigate();
  const { data, error, isLoading, reload } = useAsync(useCallback(() => api.notifications.list(), [api]));
  const open = useSubmit(async (alert) => {
    if (!alert.is_read) await api.notifications.markRead(alert.notification_id);
    navigate(alert.link);
  });

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  return (
    <div>
      <PageHeader
        breadcrumb={["Workspace", "Notifications"]}
        title="Notifications & Alerts"
        subtitle={`${data.unread_count} unread`}
      />
      {open.error && <Alert tone="error">{open.error}</Alert>}
      <Card>
        {data.alerts.length === 0 && (
          <p className="px-5 py-10 text-center text-muted-foreground">You have no alerts.</p>
        )}
        <ul>
          {data.alerts.map((alert) => (
            <li
              key={alert.notification_id}
              className={cn(
                "flex items-center justify-between gap-4 border-b px-5 py-4 last:border-0",
                !alert.is_read && "bg-accent/40",
              )}
            >
              <div className="flex items-center gap-3">
                <Bell
                  className={cn("h-4 w-4", alert.is_read ? "text-muted-foreground" : "text-primary")}
                  aria-hidden="true"
                />
                <div>
                  <p className={cn("text-sm", !alert.is_read && "font-semibold")}>
                    {ALERT_EVENTS[alert.event_type].label} · {alert.project_name}
                  </p>
                  <p className="text-xs text-muted-foreground">{formatDateTime(alert.created_at)}</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Badge tone={ALERT_EVENTS[alert.event_type].tone}>{alert.is_read ? "Read" : "New"}</Badge>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => open.submit(alert)}
                  disabled={open.isSubmitting}
                >
                  Open
                </Button>
              </div>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
