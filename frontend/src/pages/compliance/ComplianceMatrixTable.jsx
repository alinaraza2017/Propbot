import { Card } from "@/components/ui/Card";
import { modelName } from "@/lib/complianceReadiness";
import { formatDateTime } from "@/lib/format";
import { ComplianceCell } from "@/pages/compliance/ComplianceCell";

const KIND_LABELS = Object.freeze({
  numeric: "Numeric requirement",
  boolean: "Yes/no requirement",
  descriptive: "Descriptive requirement",
});
const LEGEND = Object.freeze([
  { code: "FC", label: "Fully Compliant", dot: "bg-green-600" },
  { code: "PC", label: "Partial", dot: "bg-amber-500" },
  { code: "NC", label: "Non-Compliant", dot: "bg-red-600" },
]);

/**
 * W-14 matrix: one row per rated requirement and one rating column per compared model.
 * Implements FR-3.3, FR-3.5, FR-3.8, FR-3.10.
 */
export function ComplianceMatrixTable({ matrix, canEdit, onOverride }) {
  const cellOf = (requirement, model) => requirement.cells.find((cell) => cell.model_id === model.model_id);
  return (
    <Card>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
              <th scope="col" className="px-4 py-3">
                Requirement
              </th>
              {matrix.models.map((model) => (
                <th key={model.model_id} scope="col" className="min-w-56 px-4 py-3">
                  {modelName(model)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.requirements.map((requirement) => (
              <tr key={requirement.requirement_id} className="border-b last:border-0">
                <th scope="row" className="max-w-sm px-4 py-4 text-left align-top font-normal">
                  <p className="font-bold">{requirement.req_code}</p>
                  <p>{requirement.text}</p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {requirement.target ?? KIND_LABELS[requirement.kind]}
                  </p>
                </th>
                {matrix.models.map((model) => (
                  <ComplianceCell
                    key={model.model_id}
                    cell={cellOf(requirement, model)}
                    canEdit={canEdit}
                    onOverride={(cell) => onOverride(requirement, model, cell)}
                  />
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 border-t px-4 py-3 text-xs text-muted-foreground">
        <ul className="flex gap-4">
          {LEGEND.map((entry) => (
            <li key={entry.code} className="flex items-center gap-1">
              <span className={`h-2 w-2 rounded-full ${entry.dot}`} aria-hidden="true" />
              {entry.code} {entry.label}
            </li>
          ))}
        </ul>
        {matrix.generated_at && <p className="italic">Generated {formatDateTime(matrix.generated_at)}</p>}
      </div>
    </Card>
  );
}
