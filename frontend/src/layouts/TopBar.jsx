import { LogOut } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { AlertBell } from "@/components/AlertBell";
import { SearchInput } from "@/components/SearchInput";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/hooks/useAuth";
import { PERMISSIONS } from "@/lib/permissions";
import { ROLE_LABELS } from "@/lib/roles";

/** Top bar with the vault search (FR-9.3), the alert bell (FR-17.4), the signed-in user's name, role, initials and sign-out. */
export function TopBar() {
  const { user, signOut, can } = useAuth();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");

  const search = (event) => {
    event.preventDefault();
    if (query.trim()) navigate(`/vault?q=${encodeURIComponent(query.trim())}`);
  };

  const initials = user.name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return (
    <header className="flex h-[76px] items-center justify-between gap-6 border-b bg-card px-10">
      <form onSubmit={search} role="search" className="max-w-xl flex-1">
        {can(PERMISSIONS.SEARCH_VAULT) && (
          <SearchInput label="Search projects, clients, equipment…" value={query} onChange={setQuery} />
        )}
      </form>
      <div className="flex items-center gap-3">
        {user.org_id && <AlertBell />}
        <div className="text-right">
          <p className="text-sm font-semibold">{user.name}</p>
          <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {ROLE_LABELS[user.role]}
          </p>
        </div>
        <span className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-sm font-bold text-primary-foreground">
          {initials}
        </span>
        <Button variant="ghost" size="sm" onClick={signOut} aria-label="Sign out" title="Sign out">
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
