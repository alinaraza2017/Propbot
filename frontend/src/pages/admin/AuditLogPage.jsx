import { Download, Lock } from "lucide-react";
import { useCallback, useState } from "react";

import { AuditActionBadge } from "@/components/AuditActionBadge";
import { AuditDetails } from "@/components/AuditDetails";
import { ErrorState } from "@/components/ErrorState";
import { FormField } from "@/components/FormField";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { saveBlob } from "@/lib/download";
import { formatDateTime } from "@/lib/format";

const PAGE_SIZE = 25;
const EMPTY_FILTERS = { user_id: "", project_id: "", action_type: "", date_from: "", date_to: "" };

const COLUMNS = [
  {
    key: "timestamp",
    header: "Timestamp",
    className: "whitespace-nowrap",
    render: (record) => formatDateTime(record.timestamp),
  },
  {
    key: "user",
    header: "User",
    render: (record) => <p className="font-semibold">{record.user_name}</p>,
  },
  {
    key: "action",
    header: "Action type",
    render: (record) => <AuditActionBadge actionType={record.action_type} />,
  },
  { key: "project", header: "Project", render: (record) => record.project_name ?? "—" },
  {
    key: "details",
    header: "details_json",
    render: (record) => <AuditDetails details={record.details_json} />,
  },
];

/** Converts the form's local dates into the inclusive timestamp range the API expects. */
function toCriteria(filters) {
  const criteria = {
    user_id: filters.user_id,
    project_id: filters.project_id,
    action_type: filters.action_type,
  };
  if (filters.date_from) criteria.date_from = new Date(`${filters.date_from}T00:00:00`).toISOString();
  if (filters.date_to) criteria.date_to = new Date(`${filters.date_to}T23:59:59.999`).toISOString();
  return Object.fromEntries(Object.entries(criteria).filter(([, value]) => value));
}

/**
 * W-41 Audit Log: insert-only record of significant actions, filterable and exportable as CSV.
 * Implements FR-15.1, FR-15.2, FR-15.3, FR-15.4, FR-15.5.
 */
export function AuditLogPage() {
  const { api } = useAuth();
  const [draft, setDraft] = useState(EMPTY_FILTERS);
  const [criteria, setCriteria] = useState({});
  const [offset, setOffset] = useState(0);
  const [exportError, setExportError] = useState(null);

  const options = useAsync(
    useCallback(async () => {
      const [users, projects, actionTypes] = await Promise.all([
        api.users.list(),
        api.projects.search(),
        api.audit.actionTypes(),
      ]);
      return { users, projects, actionTypes };
    }, [api]),
  );
  const page = useAsync(
    useCallback(() => api.audit.filter(criteria, offset, PAGE_SIZE), [api, criteria, offset]),
  );

  const update = (field) => (event) => setDraft({ ...draft, [field]: event.target.value });

  const applyFilters = (event) => {
    event.preventDefault();
    setOffset(0);
    setCriteria(toCriteria(draft));
  };

  const exportCsv = async () => {
    setExportError(null);
    try {
      saveBlob(await api.audit.exportCsv(criteria), "audit_log.csv");
    } catch (error) {
      setExportError(error.message);
    }
  };

  const total = page.data?.total ?? 0;
  const pageNumber = Math.floor(offset / PAGE_SIZE) + 1;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <>
      <PageHeader
        breadcrumb={["Admin", "Audit Log"]}
        title="Audit Log"
        subtitle="Immutable record of every significant action across all projects."
        actions={
          <Button onClick={exportCsv}>
            <Download className="h-4 w-4" /> Export CSV (filtered)
          </Button>
        }
      />
      <Alert tone="info" icon={Lock} className="mb-6">
        <strong>Insert-only.</strong> The audit_logs table has no DELETE or UPDATE permission for any
        application role, enforced at the database level. Records cannot be edited or removed here.
      </Alert>
      {exportError && (
        <Alert tone="error" className="mb-6">
          {exportError}
        </Alert>
      )}
      <Card className="mb-6 p-5">
        <form
          onSubmit={applyFilters}
          className="grid items-end gap-4 md:grid-cols-3 xl:grid-cols-[1fr_1fr_1fr_1fr_1fr_auto]"
        >
          <FormField id="filter-user" label="User">
            <Select id="filter-user" value={draft.user_id} onChange={update("user_id")}>
              <option value="">All users</option>
              {options.data?.users.map((user) => (
                <option key={user.user_id} value={user.user_id}>
                  {user.name}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField id="filter-project" label="Project">
            <Select id="filter-project" value={draft.project_id} onChange={update("project_id")}>
              <option value="">All projects</option>
              {options.data?.projects.map((project) => (
                <option key={project.project_id} value={project.project_id}>
                  {project.name}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField id="filter-action" label="Action type">
            <Select id="filter-action" value={draft.action_type} onChange={update("action_type")}>
              <option value="">All action types</option>
              {options.data?.actionTypes.map((actionType) => (
                <option key={actionType} value={actionType}>
                  {actionType}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField id="filter-from" label="From">
            <Input id="filter-from" type="date" value={draft.date_from} onChange={update("date_from")} />
          </FormField>
          <FormField id="filter-to" label="To">
            <Input id="filter-to" type="date" value={draft.date_to} onChange={update("date_to")} />
          </FormField>
          <Button type="submit">Apply Filters</Button>
        </form>
      </Card>
      {page.error && <ErrorState error={page.error} onRetry={page.reload} />}
      {page.isLoading && !page.data && <LoadingState />}
      {page.data && (
        <Card>
          <DataTable
            columns={COLUMNS}
            rows={page.data.items}
            rowKey={(record) => record.log_id}
            emptyText="No records match the filters."
          />
          <div className="flex items-center justify-between border-t px-5 py-3 text-sm text-muted-foreground">
            <span>
              Showing {page.data.items.length} of {total} records matching the filters
            </span>
            <span className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                disabled={offset === 0}
                onClick={() => setOffset(offset - PAGE_SIZE)}
              >
                Previous
              </Button>
              Page {pageNumber} of {pageCount}
              <Button
                variant="outline"
                size="sm"
                disabled={pageNumber >= pageCount}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Next
              </Button>
            </span>
          </div>
        </Card>
      )}
    </>
  );
}
