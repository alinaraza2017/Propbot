import { LogOut } from "lucide-react";

import { Button } from "@/components/ui/Button";
import { useAuth } from "@/hooks/useAuth";
import { ROLE_LABELS } from "@/lib/roles";

/** Top bar with the signed-in user's name, role, initials and sign-out. */
export function TopBar() {
  const { user, signOut } = useAuth();
  const initials = user.name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return (
    <header className="flex h-[76px] items-center justify-end gap-6 border-b bg-card px-10">
      <div className="flex items-center gap-3">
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
