import { Loader2 } from "lucide-react";

/** Spinner with a short message while data loads. */
export function LoadingState({ message = "Loading…" }) {
  return (
    <div className="flex items-center justify-center gap-2 py-12 text-sm text-muted-foreground" role="status">
      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
      {message}
    </div>
  );
}
