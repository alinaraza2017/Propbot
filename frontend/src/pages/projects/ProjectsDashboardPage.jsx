import { Search } from "lucide-react";
import { useCallback, useState } from "react";
import { Link } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { ProjectStatusSelect } from "@/components/ProjectStatusSelect";
import { StatusCountCards } from "@/components/StatusCountCards";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { daysUntil } from "@/lib/dates";
import { formatDateTime } from "@/lib/format";

/** Active projects first by closing date, then projects without a date. */
function byClosingDate(first, second) {
  if (!first.closing_date) return 1;
  if (!second.closing_date) return -1;
  return new Date(first.closing_date) - new Date(second.closing_date);
}

/**
 * W-05 Projects Dashboard: projects per status and active bids by closing date, with the manual
 * status change of FR-9.6. Implements FR-9.6.
 */
export function ProjectsDashboardPage() {
  const { api, user } = useAuth();
  const { data, error, isLoading, reload, setData } = useAsync(
    useCallback(() => api.projects.search(), [api]),
  );
  const [statusError, setStatusError] = useState(null);

  const projects = data ?? [];
  const activeProjects = projects.filter((project) => project.status === "active").sort(byClosingDate);
  const myActiveCount = activeProjects.filter((project) => project.member_ids.includes(user.user_id)).length;

  const replaceProject = (updated) => {
    setStatusError(null);
    setData(projects.map((project) => (project.project_id === updated.project_id ? updated : project)));
  };

  const columns = [
    {
      key: "project",
      header: "Project",
      render: (project) => (
        <Link to={`/projects/${project.project_id}`} className="hover:underline">
          <p className="font-semibold">{project.name}</p>
          <p className="text-muted-foreground">{project.telecom_client}</p>
        </Link>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (project) => (
        <ProjectStatusSelect project={project} onChanged={replaceProject} onError={setStatusError} />
      ),
    },
    { key: "team", header: "Team", render: (project) => project.member_names.join(", ") || "—" },
    {
      key: "closing",
      header: "Closing",
      render: (project) =>
        project.closing_date ? (
          <>
            <p>{formatDateTime(project.closing_date)}</p>
            <p
              className={
                daysUntil(project.closing_date) <= 14
                  ? "text-xs font-semibold text-amber-700"
                  : "text-xs text-muted-foreground"
              }
            >
              {Math.max(0, daysUntil(project.closing_date))} days left
            </p>
          </>
        ) : (
          <span className="text-muted-foreground">Not set</span>
        ),
    },
  ];

  const greeting =
    new Date().getHours() < 12
      ? "Good morning"
      : new Date().getHours() < 18
        ? "Good afternoon"
        : "Good evening";

  return (
    <>
      <PageHeader
        breadcrumb={["Projects", "Dashboard"]}
        title={`${greeting}, ${user.name.split(" ")[0]}`}
        subtitle={`You work on ${myActiveCount} of the organisation's ${activeProjects.length} active bids.`}
        actions={
          <Button variant="outline" asChild>
            <Link to="/vault">
              <Search className="h-4 w-4" /> Search Project Vault
            </Link>
          </Button>
        }
      />
      {error && <ErrorState error={error} onRetry={reload} />}
      {isLoading && !data && <LoadingState />}
      {data && (
        <>
          <StatusCountCards projects={projects} />
          {statusError && (
            <Alert tone="error" className="mb-4">
              {statusError}
            </Alert>
          )}
          <Card>
            <div className="flex items-center justify-between p-5">
              <h2 className="text-lg font-bold">Active bids by closing date</h2>
              <p className="text-sm text-muted-foreground">{activeProjects.length} active bids</p>
            </div>
            <DataTable
              columns={columns}
              rows={activeProjects}
              rowKey={(project) => project.project_id}
              emptyText="No active bids. A project starts when its RFP is uploaded."
            />
            <p className="border-t px-5 py-3 text-sm text-muted-foreground">
              Change a status with its selector: Active → Submitted → Won or Lost. Changes are manual and
              recorded against your name.{" "}
              <Link to="/vault" className="font-semibold text-brand hover:underline">
                View all {projects.length} projects in the vault ›
              </Link>
            </p>
          </Card>
        </>
      )}
    </>
  );
}
