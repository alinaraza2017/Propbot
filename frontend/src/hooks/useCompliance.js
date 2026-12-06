import { useCallback } from "react";

import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";

/**
 * Loads a project's compliance matrix and applies changes that return the updated matrix (W-13, W-14).
 * `apply(request)` throws on failure (for dialogs with their own error); `change` and `runCheck` track
 * pending state and the error message of edits and of the compliance run.
 */
export function useCompliance(projectId) {
  const { api } = useAuth();
  const { data, error, isLoading, reload, setData } = useAsync(
    useCallback(() => api.compliance.get(projectId), [api, projectId]),
  );
  const apply = useCallback(
    async (request) => {
      const matrix = await request(api.compliance);
      setData(matrix);
      return matrix;
    },
    [api, setData],
  );
  const change = useSubmit(apply);
  const runCheck = useSubmit(() => apply((compliance) => compliance.run(projectId)));
  return { matrix: data, error, isLoading, reload, apply, change, runCheck };
}
