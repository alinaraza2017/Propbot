import { createContext } from "react";

/**
 * Holds the signed-in user, the resource APIs and the sign-in/sign-out actions.
 * Provided by AuthProvider; read through the useAuth and useApi hooks.
 */
export const AuthContext = createContext(null);
