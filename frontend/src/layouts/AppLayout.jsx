import { Outlet } from "react-router-dom";

import { Sidebar } from "@/layouts/Sidebar";
import { TopBar } from "@/layouts/TopBar";

/** Shell of every signed-in screen: role-based sidebar, top bar and the routed page (USE-1). */
export function AppLayout() {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main className="flex-1 px-10 py-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
