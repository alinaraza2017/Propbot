import { Navigate, Route, Routes } from "react-router-dom";

import { RequirePermission } from "@/components/RequirePermission";
import { useAuth } from "@/hooks/useAuth";
import { AppLayout } from "@/layouts/AppLayout";
import { ProjectLayout } from "@/layouts/ProjectLayout";
import { homePath } from "@/layouts/navigation";
import { PERMISSIONS } from "@/lib/permissions";
import { ChecklistPage } from "@/pages/checklist/ChecklistPage";
import { CompliancePage } from "@/pages/compliance/CompliancePage";
import { NotificationsPage } from "@/pages/notifications/NotificationsPage";
import { SpecificationPage } from "@/pages/compliance/SpecificationPage";
import { AuditLogPage } from "@/pages/admin/AuditLogPage";
import { CreateWorkspacePage } from "@/pages/admin/CreateWorkspacePage";
import { OrganisationsPage } from "@/pages/admin/OrganisationsPage";
import { UsersPage } from "@/pages/admin/UsersPage";
import { ActivateAccountPage } from "@/pages/auth/ActivateAccountPage";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { ResetPasswordPage } from "@/pages/auth/ResetPasswordPage";
import { ProjectsDashboardPage } from "@/pages/projects/ProjectsDashboardPage";
import { ProjectTimelinePage } from "@/pages/projects/ProjectTimelinePage";
import { ProjectVaultPage } from "@/pages/projects/ProjectVaultPage";
import { VaultSearchPage } from "@/pages/projects/VaultSearchPage";
import { ClosingDatePage } from "@/pages/rfp/ClosingDatePage";
import { NewProjectPage } from "@/pages/rfp/NewProjectPage";
import { RequirementRegistryPage } from "@/pages/rfp/RequirementRegistryPage";
import { RfpAnalysisPage } from "@/pages/rfp/RfpAnalysisPage";
import { EngineerTasksPage } from "@/pages/tasks/EngineerTasksPage";
import { ProjectTasksPage } from "@/pages/tasks/ProjectTasksPage";

/** Sends the signed-in user to the first screen their role may open. */
function Home() {
  const { can } = useAuth();
  return <Navigate to={homePath(can)} replace />;
}

/** W-05 for engineers, reviewers and Org Admins; the Read-only role starts in the vault (W-47). */
function ProjectsHome() {
  const { user } = useAuth();
  return user.role === "read_only" ? <Navigate to="/vault" replace /> : <ProjectsDashboardPage />;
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
        <Route path="/projects" element={guarded(PERMISSIONS.VIEW_PROJECTS, <ProjectsHome />)} />
        <Route path="/projects/new" element={guarded(PERMISSIONS.CREATE_PROJECT, <NewProjectPage />)} />
        <Route path="/vault" element={guarded(PERMISSIONS.SEARCH_VAULT, <VaultSearchPage />)} />
        <Route path="/tasks" element={guarded(PERMISSIONS.MANAGE_TASKS, <EngineerTasksPage />)} />
        <Route path="/notifications" element={<NotificationsPage />} />
        <Route path="/projects/:projectId" element={guarded(PERMISSIONS.VIEW_PROJECTS, <ProjectLayout />)}>
          <Route index element={<Navigate to="rfp" replace />} />
          <Route path="rfp" element={<RfpAnalysisPage />} />
          <Route path="closing-date" element={<ClosingDatePage />} />
          <Route path="requirements" element={<RequirementRegistryPage />} />
          <Route path="compliance" element={<CompliancePage />} />
          <Route path="compliance/specifications" element={<SpecificationPage />} />
          <Route path="checklist" element={<ChecklistPage />} />
          <Route path="tasks" element={<ProjectTasksPage />} />
          <Route path="vault" element={<ProjectVaultPage />} />
          <Route
            path="timeline"
            element={guarded(PERMISSIONS.VIEW_PROJECT_TIMELINE, <ProjectTimelinePage />)}
          />
        </Route>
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
