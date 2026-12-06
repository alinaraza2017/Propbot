import { useOutletContext } from "react-router-dom";

/** Returns `{ project, reloadProject }` provided by ProjectLayout to the project tab pages. */
export function useProject() {
  return useOutletContext();
}
