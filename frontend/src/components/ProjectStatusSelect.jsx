import { useState } from "react";

import { ProjectStatusBadge } from "@/components/ProjectStatusBadge";
import { useAuth } from "@/hooks/useAuth";
import { PERMISSIONS } from "@/lib/permissions";
import { NEXT_STATUSES, PROJECT_STATUSES } from "@/lib/projectStatus";

/**
 * Status badge that the engineer or Org Admin can change manually (FR-9.6).
 * Other roles see the badge only; the change is recorded in the audit log by the server.
 */
export function ProjectStatusSelect({ project, onChanged, onError }) {
  const { api, can } = useAuth();
  const [isSaving, setIsSaving] = useState(false);
  const nextStatuses = NEXT_STATUSES[project.status];
  if (!can(PERMISSIONS.SET_PROJECT_STATUS) || nextStatuses.length === 0) {
    return <ProjectStatusBadge status={project.status} />;
  }

  const change = async (event) => {
    setIsSaving(true);
    try {
      onChanged(await api.projects.setStatus(project.project_id, event.target.value));
    } catch (error) {
      onError(error.message);
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <select
      aria-label={`Status of ${project.name}`}
      value={project.status}
      onChange={change}
      disabled={isSaving}
      className="rounded border border-input bg-violet-50 px-2 py-1 text-xs font-bold uppercase tracking-wide text-violet-800"
    >
      {[project.status, ...nextStatuses].map((status) => (
        <option key={status} value={status}>
          {PROJECT_STATUSES[status].label}
        </option>
      ))}
    </select>
  );
}
