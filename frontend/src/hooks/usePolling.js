import { useEffect } from "react";

/**
 * Calls `poll` every `intervalMs` while `isActive` is true (parsing progress, USE-4).
 * @param {() => void} poll stable callback (wrap it in useCallback)
 * @param {boolean} isActive whether to keep polling
 * @param {number} intervalMs delay between calls
 */
export function usePolling(poll, isActive, intervalMs) {
  useEffect(() => {
    if (!isActive) return undefined;
    const timer = window.setInterval(poll, intervalMs);
    return () => window.clearInterval(timer);
  }, [poll, isActive, intervalMs]);
}
