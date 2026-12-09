import { AlertTriangle, FileText, Upload } from "lucide-react";
import { useRef } from "react";

import { ChecklistStatusLabel } from "@/components/ChecklistStatusLabel";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Select";
import { TEAM_LABELS } from "@/lib/teams";

/** Mandatory / Optional pill; mandatory items are red-toned as in W-11 (FR-2.2). */
function TypeBadge({ isMandatory }) {
  return isMandatory ? <Badge tone="rose">Mandatory</Badge> : <Badge>Optional</Badge>;
}

/**
 * One W-11 checklist row: document, type (changeable by editors), team, status and the one-click
 * tick-off or file upload. Implements FR-2.2, FR-2.3, FR-2.5, FR-2.7.
 */
export function ChecklistItemRow({ item, canEdit, isBusy, onSetMandatory, onCollect, onOpenFile }) {
  const fileInput = useRef(null);
  const needsAttention = item.is_mandatory && !item.is_collected;
  const Icon = needsAttention ? AlertTriangle : FileText;

  const chooseFile = (event) => {
    const [file] = event.target.files;
    event.target.value = "";
    if (file) onCollect(item, file);
  };

  return (
    <tr className="border-b last:border-0">
      <td className="px-5 py-4">
        <div className="flex items-start gap-2">
          <Icon
            className={
              needsAttention ? "mt-0.5 h-4 w-4 text-red-700" : "mt-0.5 h-4 w-4 text-muted-foreground"
            }
            aria-hidden="true"
          />
          <div>
            <p className="font-semibold">
              {item.document_name}
              {item.is_custom && (
                <Badge tone="violet" className="ml-2">
                  Custom
                </Badge>
              )}
            </p>
            {item.source_sentence && (
              <p className="mt-1 max-w-xl text-xs text-muted-foreground">{item.source_sentence}</p>
            )}
          </div>
        </div>
      </td>
      <td className="px-5 py-4">
        {canEdit ? (
          <Select
            aria-label={`Type of ${item.document_name}`}
            className="h-8 w-36"
            value={item.is_mandatory ? "mandatory" : "optional"}
            onChange={(event) => onSetMandatory(item, event.target.value === "mandatory")}
            disabled={isBusy}
          >
            <option value="mandatory">Mandatory</option>
            <option value="optional">Optional</option>
          </Select>
        ) : (
          <TypeBadge isMandatory={item.is_mandatory} />
        )}
      </td>
      <td className="px-5 py-4">{TEAM_LABELS[item.responsible_team]}</td>
      <td className="px-5 py-4">
        <ChecklistStatusLabel isCollected={item.is_collected} />
        {item.file_name && (
          <Button variant="link" size="sm" className="block h-auto px-0" onClick={() => onOpenFile(item)}>
            {item.file_name}
          </Button>
        )}
      </td>
      <td className="px-5 py-4">
        {canEdit && !item.is_collected && (
          <div className="flex justify-end gap-2">
            <Button size="sm" onClick={() => onCollect(item)} disabled={isBusy}>
              Mark collected
            </Button>
            <Button size="sm" variant="outline" onClick={() => fileInput.current.click()} disabled={isBusy}>
              <Upload className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
              Upload
            </Button>
            <input
              ref={fileInput}
              type="file"
              className="hidden"
              aria-label={`File for ${item.document_name}`}
              onChange={chooseFile}
            />
          </div>
        )}
      </td>
    </tr>
  );
}
