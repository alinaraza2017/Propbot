import { CheckCircle2, FileText } from "lucide-react";
import { useState } from "react";

import { ConfidenceBadge } from "@/components/ConfidenceBadge";
import { FileDropZone } from "@/components/FileDropZone";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { modelName } from "@/lib/complianceReadiness";

/** Parameter value with its unit. */
function valueText(parameter) {
  return [parameter.value, parameter.unit].filter((part) => part !== null && part !== "").join(" ");
}

/** Read-only parameter table of a model from the internal specification database. */
function DatabaseParameters({ model }) {
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
          <th scope="col" className="py-2">
            Parameter
          </th>
          <th scope="col" className="py-2">
            Value
          </th>
          <th scope="col" className="py-2">
            Source
          </th>
        </tr>
      </thead>
      <tbody>
        {model.parameters.map((parameter) => (
          <tr key={parameter.key} className="border-b last:border-0">
            <td className="py-3">{parameter.label}</td>
            <td className="py-3">{valueText(parameter)}</td>
            <td className="py-3">
              <Badge>DB</Badge>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/**
 * One W-13 card: database parameters ("no confirmation needed"), or the datasheet upload and the extracted
 * parameters with page, confidence, selection, "Edit value" and "Confirm all". Implements FR-3.2.
 */
export function SpecificationCard({ model, canEdit, isBusy, onUpload, onConfirm, onEdit }) {
  const [selectedKeys, setSelectedKeys] = useState([]);
  const isDatabase = model.spec_source === "database";
  const confirmedCount = model.parameters.filter((parameter) => parameter.is_confirmed).length;
  const toggle = (key) =>
    setSelectedKeys(
      selectedKeys.includes(key) ? selectedKeys.filter((item) => item !== key) : [...selectedKeys, key],
    );
  const selected = model.parameters.filter((parameter) => selectedKeys.includes(parameter.key));
  const confirm = async (keys) => {
    if (await onConfirm(model, keys)) setSelectedKeys([]);
  };

  return (
    <Card className="space-y-4 p-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold">{modelName(model)}</h3>
          <p className="text-sm text-muted-foreground">{model.category}</p>
        </div>
        <Badge tone={isDatabase ? "green" : "amber"}>
          {isDatabase ? "Internal spec database" : "Datasheet upload"}
        </Badge>
      </div>
      {isDatabase ? (
        <>
          <p className="text-sm text-muted-foreground">
            Parameters retrieved from the internal specification database. No confirmation needed.
          </p>
          <DatabaseParameters model={model} />
        </>
      ) : (
        <>
          {model.datasheet_name && (
            <div className="flex items-center justify-between rounded-md border border-dashed p-3 text-sm">
              <span className="flex items-center gap-2 font-semibold">
                <FileText className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
                {model.datasheet_name}
              </span>
              <span className="flex items-center gap-1 text-green-700">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                Parsed
              </span>
            </div>
          )}
          <p className="text-sm text-muted-foreground">
            Not found in the internal database. Extracted parameters must be confirmed by the engineer before
            use.
          </p>
          {canEdit && (
            <FileDropZone
              title={model.datasheet_name ? "Replace the OEM datasheet" : "Upload the OEM datasheet"}
              accept=".pdf"
              hint="PDF · max 50 MB"
              onFile={(file) => onUpload(model, file)}
            />
          )}
          {model.parameters.length > 0 && (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  <th scope="col" className="w-8 py-2">
                    <span className="sr-only">Select</span>
                  </th>
                  <th scope="col" className="py-2">
                    Parameter
                  </th>
                  <th scope="col" className="py-2">
                    Extracted value
                  </th>
                  <th scope="col" className="py-2">
                    Confidence
                  </th>
                </tr>
              </thead>
              <tbody>
                {model.parameters.map((parameter) => (
                  <tr key={parameter.key} className="border-b last:border-0">
                    <td className="py-3">
                      <input
                        type="checkbox"
                        aria-label={`Select ${parameter.label}`}
                        checked={selectedKeys.includes(parameter.key)}
                        onChange={() => toggle(parameter.key)}
                        disabled={!canEdit}
                        className="h-4 w-4 accent-primary"
                      />
                    </td>
                    <td className="py-3">
                      {parameter.label}
                      {parameter.is_confirmed && (
                        <span className="ml-2 text-xs font-semibold text-green-700">Confirmed</span>
                      )}
                    </td>
                    <td className="py-3">
                      {valueText(parameter)}
                      {parameter.page && <p className="text-xs text-muted-foreground">p.{parameter.page}</p>}
                    </td>
                    <td className="py-3">
                      <ConfidenceBadge needsReview={parameter.confidence !== "confident"} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">
              {confirmedCount} of {model.parameters.length} parameters confirmed
            </p>
            {canEdit && model.parameters.length > 0 && (
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => onEdit(model, selected[0])}
                  disabled={selected.length !== 1 || isBusy}
                  title={selected.length === 1 ? undefined : "Select one parameter to edit"}
                >
                  Edit value
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => confirm(selectedKeys)}
                  disabled={selected.length === 0 || isBusy}
                  title={selected.length === 0 ? "Select the parameters you checked" : undefined}
                >
                  Confirm selected
                </Button>
                <Button variant="brandOutline" size="sm" onClick={() => confirm(null)} disabled={isBusy}>
                  Confirm all
                </Button>
              </div>
            )}
          </div>
        </>
      )}
    </Card>
  );
}
