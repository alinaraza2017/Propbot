import { useCallback, useState } from "react";

/**
 * Wraps a form action: tracks the pending state and the error message to show in a red alert.
 * `isRetryable` is true when the AI or storage service was unavailable, so the screen offers a retry (REL-5).
 * @param {(...args: unknown[]) => Promise<unknown>} action the async action
 * @returns {{ submit: Function, isSubmitting: boolean, error: string|null, isRetryable: boolean, clearError: Function }}
 */
export function useSubmit(action) {
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const [isRetryable, setIsRetryable] = useState(false);

  const submit = useCallback(
    async (...args) => {
      setIsSubmitting(true);
      setError(null);
      try {
        return await action(...args);
      } catch (submitError) {
        setError(submitError.message);
        setIsRetryable(Boolean(submitError.isRetryable));
        return undefined;
      } finally {
        setIsSubmitting(false);
      }
    },
    [action],
  );

  return { submit, isSubmitting, error, isRetryable, clearError: () => setError(null) };
}
