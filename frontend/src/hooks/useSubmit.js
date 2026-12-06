import { useCallback, useState } from "react";

/**
 * Wraps a form action: tracks the pending state and the error message to show in a red alert.
 * @param {(...args: unknown[]) => Promise<unknown>} action the async action
 * @returns {{ submit: Function, isSubmitting: boolean, error: string|null, clearError: Function }}
 */
export function useSubmit(action) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const submit = useCallback(
    async (...args) => {
      setIsSubmitting(true);
      setError(null);
      try {
        return await action(...args);
      } catch (submitError) {
        setError(submitError.message);
        return undefined;
      } finally {
        setIsSubmitting(false);
      }
    },
    [action],
  );

  return { submit, isSubmitting, error, clearError: () => setError(null) };
}
