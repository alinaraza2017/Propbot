import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";

/** Red blocking error with a "Try again" button (REL-5, Section 2.8.1). */
export function ErrorState({ error, onRetry }) {
  const action = onRetry && (
    <Button variant="outline" size="sm" onClick={onRetry}>
      Try again
    </Button>
  );
  return (
    <Alert tone="error" action={action}>
      {error.message}
    </Alert>
  );
}
