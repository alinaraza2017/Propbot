import { Plus } from "lucide-react";
import { useCallback, useState } from "react";
import { Link } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { SearchInput } from "@/components/SearchInput";
import { StatCard } from "@/components/StatCard";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { formatDate } from "@/lib/format";

const COLUMNS = [
  {
    key: "name",
    header: "Organisation",
    render: (organisation) => (
      <div className="flex items-center gap-3">
        <span className="flex h-9 w-9 items-center justify-center rounded-md bg-violet-100 font-semibold text-brand">
          {organisation.name[0]}
        </span>
        <span className="font-semibold">{organisation.name}</span>
      </div>
    ),
  },
  {
    key: "admin",
    header: "Initial admin",
    render: (organisation) => organisation.initial_admin_email ?? "—",
  },
  {
    key: "users",
    header: "Active users",
    render: (organisation) => <span className="font-semibold">{organisation.active_user_count}</span>,
  },
  { key: "created", header: "Created", render: (organisation) => formatDate(organisation.created_at) },
];

/** W-34 Organisations List: every company workspace with its active user count. Implements FR-12.3. */
export function OrganisationsPage() {
  const { api } = useAuth();
  const [query, setQuery] = useState("");
  const { data, error, isLoading, reload } = useAsync(useCallback(() => api.organisations.list(), [api]));

  const organisations = data ?? [];
  const visible = organisations.filter((organisation) =>
    organisation.name.toLowerCase().includes(query.toLowerCase()),
  );
  const thisYear = new Date().getFullYear();

  return (
    <>
      <PageHeader
        breadcrumb={["Platform", "Organisations"]}
        title="Organisations"
        subtitle="All company workspaces on the platform."
        actions={
          <Button asChild>
            <Link to="/organisations/new">
              <Plus className="h-4 w-4" /> Create Company Workspace
            </Link>
          </Button>
        }
      />
      {error && <ErrorState error={error} onRetry={reload} />}
      {isLoading && <LoadingState />}
      {data && (
        <>
          <div className="mb-6 grid gap-6 md:grid-cols-3">
            <StatCard label="Organisations" value={organisations.length} />
            <StatCard
              label="Active users (all organisations)"
              value={organisations.reduce((sum, row) => sum + row.active_user_count, 0)}
            />
            <StatCard
              label="Created this year"
              value={
                organisations.filter((row) => new Date(row.created_at).getFullYear() === thisYear).length
              }
            />
          </div>
          <Card>
            <div className="flex items-center justify-between gap-4 p-5">
              <SearchInput
                label="Search organisations…"
                value={query}
                onChange={setQuery}
                className="w-full max-w-sm"
              />
              <p className="text-sm text-muted-foreground">{visible.length} organisations</p>
            </div>
            <DataTable
              columns={COLUMNS}
              rows={visible}
              rowKey={(row) => row.org_id}
              emptyText="No organisations yet."
            />
          </Card>
        </>
      )}
    </>
  );
}
