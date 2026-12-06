import { Plus } from "lucide-react";
import { Link, NavLink } from "react-router-dom";

import { BrandMark } from "@/components/BrandMark";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/hooks/useAuth";
import { NAVIGATION_ITEMS } from "@/layouts/navigation";
import { cn } from "@/lib/cn";
import { PERMISSIONS } from "@/lib/permissions";

/** Role-based sidebar of the mockups: only screens the role may open are listed (FR-13.1). */
export function Sidebar() {
  const { can } = useAuth();
  return (
    <aside className="flex w-64 shrink-0 flex-col border-r bg-muted/40">
      <BrandMark className="px-8 py-8" />
      <nav aria-label="Main" className="flex flex-col">
        {NAVIGATION_ITEMS.filter((item) => can(item.permission)).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 border-r-4 px-8 py-3 text-[15px] transition-colors hover:bg-accent",
                isActive ? "border-primary bg-accent font-semibold text-primary" : "border-transparent",
              )
            }
          >
            <Icon className="h-4 w-4" aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      {can(PERMISSIONS.CREATE_PROJECT) && (
        <div className="mt-auto p-5">
          {/* A project is created by uploading its RFP (FR-1.1, mockup note on "+ New Project"). */}
          <Button asChild size="lg" className="w-full">
            <Link to="/projects/new">
              <Plus className="h-4 w-4" aria-hidden="true" /> New Project
            </Link>
          </Button>
        </div>
      )}
    </aside>
  );
}
