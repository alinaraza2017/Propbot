import { useState } from "react";

import { RequirementStatusBadge } from "@/components/RequirementStatusBadge";
import { SectionCategoryBadge } from "@/components/SectionCategoryBadge";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";

/**
 * One registry row of W-09 with selection, inline edit and the accept/reject actions. Only proposed
 * requirements can change (Figure 3.50). Implements FR-1.10.
 */
export function RequirementRow({ requirement, isSelected, canEdit, onToggle, onDecide, onEdit, isBusy }) {
  const [draft, setDraft] = useState(null);
  const isProposed = requirement.status === "proposed";

  const save = async () => {
    if (await onEdit(requirement, draft)) setDraft(null);
  };

  return (
    <tr className="border-b align-top last:border-0">
      <td className="px-5 py-4">
        <input
          type="checkbox"
          className="h-4 w-4 accent-primary"
          checked={isSelected}
          disabled={!canEdit || requirement.status === "merged" || requirement.status === "rejected"}
          onChange={() => onToggle(requirement)}
          aria-label={`Select ${requirement.req_code}`}
        />
      </td>
      <td className="whitespace-nowrap px-5 py-4 font-bold">{requirement.req_code}</td>
      <td className="px-5 py-4">
        {draft === null ? (
          <p className={cn(requirement.status === "rejected" && "text-muted-foreground line-through")}>
            {requirement.text}
          </p>
        ) : (
          <textarea
            className="w-full rounded-md border border-primary p-2 text-sm focus:outline-none"
            rows={3}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            aria-label={`Text of ${requirement.req_code}`}
          />
        )}
        {requirement.merged_into && (
          <p className="mt-1 text-xs font-semibold text-muted-foreground">
            Merged into {requirement.merged_into}
          </p>
        )}
      </td>
      <td className="px-5 py-4">
        <SectionCategoryBadge category={requirement.category} />
      </td>
      <td className="px-5 py-4">
        <RequirementStatusBadge status={requirement.status} />
      </td>
      <td className="px-5 py-4">
        {canEdit && isProposed && draft === null && (
          <div className="flex flex-wrap gap-2">
            <Button size="sm" disabled={isBusy} onClick={() => onDecide(requirement, "accepted")}>
              Accept
            </Button>
            <Button size="sm" variant="outline" disabled={isBusy} onClick={() => setDraft(requirement.text)}>
              Edit
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={isBusy}
              onClick={() => onDecide(requirement, "rejected")}
            >
              Reject
            </Button>
          </div>
        )}
        {draft !== null && (
          <div className="flex gap-2">
            <Button size="sm" disabled={isBusy || !draft.trim()} onClick={save}>
              Save
            </Button>
            <Button size="sm" variant="outline" onClick={() => setDraft(null)}>
              Cancel
            </Button>
          </div>
        )}
      </td>
    </tr>
  );
}
