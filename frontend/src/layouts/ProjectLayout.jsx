import { useCallback } from "react";
import { NavLink, Outlet, useParams } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { ProjectStatusSelect } from "@/components/ProjectStatusSelect";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { PROJECT_TABS } from "@/layouts/projectTabs";
import { cn } from "@/lib/cn";

/**
 * Frame of every project screen: project name, client, status and the tabs the role may open.
 * The loaded project is passed to the tab pages through the router outlet context.
 */
export function ProjectLayout() {
  const { projectId } = useParams();
  const { api, can } = useAuth();
  const {
    data: project,
    error,
    isLoading,
    reload,
    setData,
  } = useAsync(useCallback(() => api.projects.get(projectId), [api, projectId]));

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !project) return <LoadingState />;

  return (
    <>
      <div className="mb-6">
        <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
          Projects › {project.telecom_client}
        </p>
        <div className="mt-1 flex flex-wrap items-center gap-3">
          <h1 className="text-3xl font-extrabold tracking-tight">{project.name}</h1>
          <ProjectStatusSelect project={project} onChanged={setData} onError={() => reload()} />
        </div>
        <nav aria-label="Project" className="mt-5 flex gap-1 border-b">
          {PROJECT_TABS.filter((tab) => can(tab.permission)).map((tab) => (
            <NavLink
              key={tab.path}
              to={tab.path}
              end
              className={({ isActive }) =>
                cn(
                  "-mb-px border-b-2 px-4 py-2 text-sm font-semibold",
                  isActive
                    ? "border-primary text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground",
                )
              }
            >
              {tab.label}
            </NavLink>
          ))}
        </nav>
      </div>
      <Outlet context={{ project, reloadProject: reload }} />
    </>
  );
}
