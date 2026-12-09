import { Plus } from "lucide-react";
import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PageHeader } from "@/components/PageHeader";
import { RoleBadge } from "@/components/RoleBadge";
import { SearchInput } from "@/components/SearchInput";
import { StatCard } from "@/components/StatCard";
import { UserStatusBadge } from "@/components/UserStatusBadge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { Select } from "@/components/ui/Select";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { formatDate } from "@/lib/format";
import { INVITABLE_ROLES, ROLE_LABELS } from "@/lib/roles";
import { DeactivateUserDialog } from "@/pages/admin/DeactivateUserDialog";
import { InviteUserDialog } from "@/pages/admin/InviteUserDialog";

const STATUS_FILTERS = Object.freeze({
  "": "Status: All",
  active: "Active",
  pending: "Invited",
  deactivated: "Deactivated",
});

/**
 * W-36 User Management: users with role, state and last sign-in; invite, resend and deactivate.
 * Implements FR-13.1, FR-13.2, FR-13.5.
 */
export function UsersPage() {
  const { api, user: currentUser } = useAuth();
  const { data, error, isLoading, reload } = useAsync(useCallback(() => api.users.list(), [api]));
  const [query, setQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [isInviteOpen, setIsInviteOpen] = useState(false);
  const [userToDeactivate, setUserToDeactivate] = useState(null);
  const [notice, setNotice] = useState(null);

  const users = data ?? [];
  const visible = users.filter(
    (user) =>
      `${user.name} ${user.email}`.toLowerCase().includes(query.toLowerCase()) &&
      (!roleFilter || user.role === roleFilter) &&
      (!statusFilter || user.status === statusFilter),
  );

  const showNotice = async (tone, text) => {
    setNotice({ tone, text });
    await reload();
  };

  const resend = async (user) => {
    try {
      await api.users.resendInvitation(user.user_id);
      await showNotice(
        "success",
        `A new activation link was sent to ${user.email}. The previous link no longer works.`,
      );
    } catch (resendError) {
      setNotice({ tone: "error", text: resendError.message });
    }
  };

  const actionFor = (user) => {
    if (user.user_id === currentUser.user_id) return <span className="text-muted-foreground">You</span>;
    if (user.status === "pending")
      return (
        <Button variant="outline" size="sm" onClick={() => resend(user)}>
          Resend
        </Button>
      );
    if (user.status === "active")
      return (
        <Button variant="destructive" size="sm" onClick={() => setUserToDeactivate(user)}>
          Deactivate
        </Button>
      );
    return null;
  };

  const columns = [
    {
      key: "user",
      header: "User",
      render: (user) => (
        <>
          <p className="font-semibold">{user.name}</p>
          <p className="text-muted-foreground">{user.email}</p>
        </>
      ),
    },
    { key: "role", header: "Role", render: (user) => <RoleBadge role={user.role} /> },
    { key: "status", header: "Status", render: (user) => <UserStatusBadge status={user.status} /> },
    {
      key: "lastActive",
      header: "Last active",
      render: (user) => (user.status === "pending" ? "Not yet activated" : formatDate(user.last_active_at)),
    },
    { key: "actions", header: "Actions", className: "text-right", render: actionFor },
  ];

  return (
    <>
      <PageHeader
        breadcrumb={["Administration", "Users"]}
        title="User Management"
        subtitle="Manage who can access your organisation's workspace."
        actions={
          <Button onClick={() => setIsInviteOpen(true)}>
            <Plus className="h-4 w-4" /> Invite User
          </Button>
        }
      />
      {notice && (
        <Alert tone={notice.tone} className="mb-6">
          {notice.text}
        </Alert>
      )}
      {error && <ErrorState error={error} onRetry={reload} />}
      {isLoading && !data && <LoadingState />}
      {data && (
        <>
          <div className="mb-6 grid gap-6 md:grid-cols-4">
            {INVITABLE_ROLES.map((role) => (
              <StatCard
                key={role}
                label={ROLE_LABELS[role]}
                value={users.filter((user) => user.role === role && user.status === "active").length}
              />
            ))}
          </div>
          <Card>
            <div className="flex flex-wrap items-center gap-3 p-5">
              <SearchInput
                label="Search users…"
                value={query}
                onChange={setQuery}
                className="w-full max-w-sm"
              />
              <Select
                aria-label="Role filter"
                value={roleFilter}
                onChange={(event) => setRoleFilter(event.target.value)}
                className="w-48"
              >
                <option value="">Role: All</option>
                {INVITABLE_ROLES.map((role) => (
                  <option key={role} value={role}>
                    {ROLE_LABELS[role]}
                  </option>
                ))}
              </Select>
              <Select
                aria-label="Status filter"
                value={statusFilter}
                onChange={(event) => setStatusFilter(event.target.value)}
                className="w-44"
              >
                {Object.entries(STATUS_FILTERS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </Select>
              <p className="ml-auto text-sm text-muted-foreground">{users.length} users · five fixed roles</p>
            </div>
            <DataTable
              columns={columns}
              rows={visible}
              rowKey={(user) => user.user_id}
              emptyText="No users match the filters."
            />
          </Card>
          <Alert tone="info" className="mt-6">
            Deactivating a user sets <strong>is_active = false</strong> and immediately invalidates all of
            their active tokens.
          </Alert>
        </>
      )}
      <InviteUserDialog
        open={isInviteOpen}
        onOpenChange={setIsInviteOpen}
        onInvited={(result) =>
          showNotice("success", `Invitation sent to ${result.user.email}. The link expires in 48 hours.`)
        }
      />
      <DeactivateUserDialog
        user={userToDeactivate}
        onOpenChange={(isOpen) => !isOpen && setUserToDeactivate(null)}
        onDeactivated={(user) => showNotice("success", `${user.name} has been deactivated.`)}
      />
    </>
  );
}
