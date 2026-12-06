import { Navigate, Route, Routes } from "react-router-dom";

import { RequirePermission } from "@/components/RequirePermission";
import { useAuth } from "@/hooks/useAuth";
import { AppLayout } from "@/layouts/AppLayout";
import { homePath } from "@/layouts/navigation";
import { PERMISSIONS } from "@/lib/permissions";
import { AuditLogPage } from "@/pages/admin/AuditLogPage";
import { CreateWorkspacePage } from "@/pages/admin/CreateWorkspacePage";
import { OrganisationsPage } from "@/pages/admin/OrganisationsPage";
import { UsersPage } from "@/pages/admin/UsersPage";
import { ActivateAccountPage } from "@/pages/auth/ActivateAccountPage";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { ResetPasswordPage } from "@/pages/auth/ResetPasswordPage";

/** Sends the signed-in user to the first screen their role may open. */
function Home() {
  const { can } = useAuth();
  return <Navigate to={homePath(can)} replace />;
}

/** Route table of the web application; every signed-in route checks the role's permission. */
export function App() {
  const guarded = (permission, page) => <RequirePermission permission={permission}>{page}</RequirePermission>;
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/activate" element={<ActivateAccountPage />} />
      <Route element={guarded(null, <AppLayout />)}>
        <Route index element={<Home />} />
        <Route
          path="/organisations"
          element={guarded(PERMISSIONS.MANAGE_ORGANISATIONS, <OrganisationsPage />)}
        />
        <Route
          path="/organisations/new"
          element={guarded(PERMISSIONS.MANAGE_ORGANISATIONS, <CreateWorkspacePage />)}
        />
        <Route path="/users" element={guarded(PERMISSIONS.MANAGE_USERS, <UsersPage />)} />
        <Route path="/audit-log" element={guarded(PERMISSIONS.VIEW_AUDIT_LOG, <AuditLogPage />)} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
