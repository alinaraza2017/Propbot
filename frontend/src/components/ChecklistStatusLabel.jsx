import { Check, XCircle } from "lucide-react";

/**
 * Collected / Missing state with icon and text, so status never relies on colour alone (USE-5).
 * Implements FR-2.5.
 */
export function ChecklistStatusLabel({ isCollected }) {
  if (isCollected) {
    return (
      <span className="inline-flex items-center gap-1 font-medium text-green-700">
        <Check className="h-4 w-4" aria-hidden="true" />
        Collected
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 font-medium text-red-700">
      <XCircle className="h-4 w-4" aria-hidden="true" />
      Missing
    </span>
  );
}
