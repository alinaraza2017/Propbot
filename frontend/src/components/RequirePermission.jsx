import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";

/**
 * Route guard: sends signed-out users to the login screen and hides screens the role may not open.
 * The API refuses the same requests with 403 (SEC-1); this only keeps the UI consistent.
 */
export function RequirePermission({ permission, children }) {
  const { user, can } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (permission && !can(permission)) return <Navigate to="/" replace />;
  return children;
}
