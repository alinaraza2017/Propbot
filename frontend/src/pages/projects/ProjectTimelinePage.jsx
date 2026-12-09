import { useCallback } from "react";

import { AuditActionBadge } from "@/components/AuditActionBadge";
import { AuditDetails } from "@/components/AuditDetails";
import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { Card } from "@/components/ui/Card";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { formatDate } from "@/lib/format";

const TIME = new Intl.DateTimeFormat("en-GB", { timeStyle: "short" });

/** W-42 Project Timeline: every audit event of the project in chronological order. Implements FR-15.6. */
export function ProjectTimelinePage() {
  const { api } = useAuth();
  const { project } = useProject();
  const { data, error, isLoading, reload } = useAsync(
    useCallback(() => api.projects.timeline(project.project_id), [api, project.project_id]),
  );

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  return (
    <>
      <Card className="p-6">
        {data.length === 0 && (
          <p className="py-8 text-center text-muted-foreground">No events recorded yet.</p>
        )}
        <ol>
          {data.map((record) => (
            <li key={record.log_id} className="grid grid-cols-[140px_24px_1fr] gap-4 pb-6 last:pb-0">
              <div className="text-right">
                <p className="font-semibold">{formatDate(record.timestamp)}</p>
                <p className="text-sm text-muted-foreground">{TIME.format(new Date(record.timestamp))}</p>
              </div>
              <div className="flex flex-col items-center">
                <span className="mt-1.5 h-3 w-3 rounded-full bg-brand" aria-hidden="true" />
                <span className="w-px flex-1 bg-border" aria-hidden="true" />
              </div>
              <div className="space-y-1">
                <AuditActionBadge actionType={record.action_type} />
                <p>
                  by <span className="font-semibold">{record.user_name}</span>
                </p>
                <AuditDetails details={record.details_json} />
              </div>
            </li>
          ))}
        </ol>
      </Card>
      <p className="mt-3 text-sm text-muted-foreground">
        {data.length} events shown · oldest first · read-only view of the audit log
      </p>
    </>
  );
}
