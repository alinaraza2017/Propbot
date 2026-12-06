import { useContext } from "react";

import { AuthContext } from "@/context/AuthContext";

/**
 * Returns `{ user, api, signIn, signOut, can }` of the current session.
 * `can(permission)` drives what the UI shows; the server still enforces every rule (SEC-1).
 */
export function useAuth() {
  const context = useContext(AuthContext);
  const can = (permission) => Boolean(context.user?.permissions.includes(permission));
  return { ...context, can };
}
