import { Eye } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { ProjectStatusBadge } from "@/components/ProjectStatusBadge";
import { SearchInput } from "@/components/SearchInput";
import { StatusCountCards } from "@/components/StatusCountCards";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { formatDate } from "@/lib/format";
import { PROJECT_STATUSES } from "@/lib/projectStatus";

const FILTER_NAMES = ["q", "telecom_client", "equipment_type", "date_from", "date_to", "status"];

const COLUMNS = [
  {
    key: "project",
    header: "Project",
    render: (project) => <p className="font-semibold">{project.name}</p>,
  },
  { key: "client", header: "Telecom company", render: (project) => project.telecom_client },
  {
    key: "equipment",
    header: "Equipment type",
    render: (project) => project.equipment_types.slice(0, 3).join(", ") || "—",
  },
  { key: "started", header: "Date started", render: (project) => formatDate(project.created_at) },
  { key: "status", header: "Status", render: (project) => <ProjectStatusBadge status={project.status} /> },
  {
    key: "open",
    header: "",
    className: "text-right",
    render: (project) => (
      <Link to={`/projects/${project.project_id}`} className="font-semibold text-brand hover:underline">
        View ›
      </Link>
    ),
  },
];

/** Reads the filters from the address bar so a search can be shared and the top-bar search can open it. */
function filtersFrom(searchParams) {
  return Object.fromEntries(FILTER_NAMES.map((name) => [name, searchParams.get(name) ?? ""]));
}

/** Converts the form's dates to the inclusive timestamps of the API and drops empty filters. */
function toCriteria(filters) {
  const criteria = { ...filters };
  if (filters.date_from) criteria.date_from = new Date(`${filters.date_from}T00:00:00`).toISOString();
  if (filters.date_to) criteria.date_to = new Date(`${filters.date_to}T23:59:59.999`).toISOString();
  return Object.fromEntries(Object.entries(criteria).filter(([, value]) => value));
}

/**
 * W-25 Project Vault and W-47 Read-only Vault View: full-text search across all projects of the
 * organisation with client, equipment, date range and status filters. Implements FR-9.3, PER-5.
 */
export function VaultSearchPage() {
  const { api, user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [draft, setDraft] = useState(() => filtersFrom(searchParams));
  const [elapsedSeconds, setElapsedSeconds] = useState(null);
  const criteriaKey = searchParams.toString();

  useEffect(() => setDraft(filtersFrom(new URLSearchParams(criteriaKey))), [criteriaKey]);

  const options = useAsync(useCallback(() => api.projects.filterOptions(), [api]));
  const allProjects = useAsync(useCallback(() => api.projects.search(), [api]));
  const results = useAsync(
    useCallback(async () => {
      const started = performance.now();
      const found = await api.projects.search(toCriteria(filtersFrom(new URLSearchParams(criteriaKey))));
      setElapsedSeconds((performance.now() - started) / 1000);
      return found;
    }, [api, criteriaKey]),
  );

  const update = (name) => (event) => setDraft({ ...draft, [name]: event.target.value });

  const applySearch = (event) => {
    event.preventDefault();
    setSearchParams(Object.fromEntries(Object.entries(draft).filter(([, value]) => value)));
  };

  const isReadOnly = user.role === "read_only";
  return (
    <>
      <PageHeader
        breadcrumb={["Vault", "Projects"]}
        title="Project Vault"
        subtitle="Search and browse past and current telecom bids."
        actions={isReadOnly && <Badge>Role: Read-only</Badge>}
      />
      {isReadOnly && (
        <Alert tone="info" icon={Eye} className="mb-6">
          <strong>View-only access.</strong> The Read-only role can search and view projects but cannot
          create, edit, approve or export anything.
        </Alert>
      )}
      {!isReadOnly && allProjects.data && <StatusCountCards projects={allProjects.data} />}
      <Card className="mb-6 p-5">
        <form onSubmit={applySearch} className="space-y-4">
          <div className="flex gap-3">
            <SearchInput
              label="Full-text search across all projects (RFP text, equipment, client)…"
              value={draft.q}
              onChange={(value) => setDraft({ ...draft, q: value })}
              className="flex-1"
            />
            <Button type="submit">Search</Button>
          </div>
          <div className="grid gap-3 md:grid-cols-5">
            <Select
              aria-label="Telecom company"
              value={draft.telecom_client}
              onChange={update("telecom_client")}
            >
              <option value="">Telecom company: All</option>
              {options.data?.telecom_clients.map((client) => (
                <option key={client} value={client}>
                  {client}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Equipment type"
              value={draft.equipment_type}
              onChange={update("equipment_type")}
            >
              <option value="">Equipment type: All</option>
              {options.data?.equipment_types.map((equipment) => (
                <option key={equipment} value={equipment}>
                  {equipment}
                </option>
              ))}
            </Select>
            <Input
              aria-label="Started from"
              type="date"
              value={draft.date_from}
              onChange={update("date_from")}
            />
            <Input
              aria-label="Started until"
              type="date"
              value={draft.date_to}
              onChange={update("date_to")}
            />
            <Select aria-label="Status" value={draft.status} onChange={update("status")}>
              <option value="">Status: All</option>
              {Object.entries(PROJECT_STATUSES).map(([status, { label }]) => (
                <option key={status} value={status}>
                  {label}
                </option>
              ))}
            </Select>
          </div>
          {results.data && elapsedSeconds !== null && (
            <p className="text-sm text-muted-foreground">
              {results.data.length} results in {elapsedSeconds.toFixed(1)} s · results return within 3 s for
              up to 500 projects
            </p>
          )}
        </form>
      </Card>
      {results.error && <ErrorState error={results.error} onRetry={results.reload} />}
      {results.isLoading && !results.data && <LoadingState message="Searching the vault…" />}
      {results.data && (
        <Card>
          <DataTable
            columns={COLUMNS}
            rows={results.data}
            rowKey={(project) => project.project_id}
            emptyText="No projects match the search."
          />
        </Card>
      )}
    </>
  );
}
