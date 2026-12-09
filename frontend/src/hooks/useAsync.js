import { useCallback, useEffect, useState } from "react";

/**
 * Runs an async loader when its dependencies change and tracks data, loading state and error.
 * @param {() => Promise<unknown>} loader function returning the data (wrap it in useCallback)
 * @returns {{ data: unknown, error: Error|null, isLoading: boolean, reload: () => Promise<void>, setData: Function }}
 */
export function useAsync(loader) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      setData(await loader());
    } catch (loadError) {
      setError(loadError);
    } finally {
      setIsLoading(false);
    }
  }, [loader]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { data, error, isLoading, reload, setData };
}
