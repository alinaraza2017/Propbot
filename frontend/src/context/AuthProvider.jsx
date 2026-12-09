import { useCallback, useMemo, useRef, useState } from "react";

import { ApiRegistry } from "@/api/ApiRegistry";
import { AuthContext } from "@/context/AuthContext";

/**
 * Keeps the 24-hour access token in memory only (never in localStorage) and exposes the
 * signed-in user to every screen. A 401 from any call signs the user out. Implements FR-13.4.
 */
export function AuthProvider({ children }) {
  const tokenRef = useRef(null);
  const [user, setUser] = useState(null);

  const signOut = useCallback(() => {
    tokenRef.current = null;
    setUser(null);
  }, []);

  const api = useMemo(
    () => new ApiRegistry({ token: () => tokenRef.current, onUnauthorized: signOut }),
    [signOut],
  );

  const signIn = useCallback(
    async (email, password) => {
      const session = await api.auth.login(email, password);
      tokenRef.current = session.access_token;
      setUser(session.user);
      return session.user;
    },
    [api],
  );

  const value = useMemo(() => ({ user, api, signIn, signOut }), [user, api, signIn, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
