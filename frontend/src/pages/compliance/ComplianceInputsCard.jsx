import { ListFilter, Plus, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { FormField } from "@/components/FormField";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { modelName } from "@/lib/complianceReadiness";
import { RunComplianceButton } from "@/pages/compliance/RunComplianceButton";

const EMPTY_MODEL = { vendor: "", model_number: "", category: "" };

/**
 * W-14 "Compliance Inputs": vendor, model number and equipment category of up to three models,
 * the compared-model chips, the specification step (W-13) and the run button. Implements FR-3.1, FR-3.8.
 */
export function ComplianceInputsCard({ projectId, matrix, canEdit, change, runCheck }) {
  const [form, setForm] = useState(EMPTY_MODEL);
  const isFull = matrix.models.length >= matrix.max_models;
  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const add = async (event) => {
    event.preventDefault();
    const model = {
      vendor: form.vendor.trim(),
      model_number: form.model_number.trim(),
      category: form.category.trim(),
    };
    if (await change.submit((api) => api.addModel(projectId, model))) setForm(EMPTY_MODEL);
  };
  const remove = (model) => change.submit((api) => api.removeModel(projectId, model.model_id));

  return (
    <Card className="space-y-5 p-6">
      <h3 className="flex items-center gap-2 text-lg font-bold">
        <ListFilter className="h-5 w-5" aria-hidden="true" />
        Compliance Inputs
      </h3>
      {canEdit && (
        <form onSubmit={add} className="space-y-4">
          <FormField id="oem-vendor" label="OEM Vendor">
            <Input id="oem-vendor" value={form.vendor} onChange={update("vendor")} maxLength={120} required />
          </FormField>
          <FormField id="model-number" label="Model Number">
            <Input
              id="model-number"
              value={form.model_number}
              onChange={update("model_number")}
              maxLength={120}
              required
            />
          </FormField>
          <FormField
            id="equipment-category"
            label="Equipment Category"
            hint="Suggestions are the equipment found in the RFP."
          >
            <Input
              id="equipment-category"
              list="equipment-categories"
              value={form.category}
              onChange={update("category")}
              maxLength={120}
              required
            />
            <datalist id="equipment-categories">
              {matrix.equipment_categories.map((category) => (
                <option key={category} value={category} />
              ))}
            </datalist>
          </FormField>
          <Button type="submit" variant="outline" className="w-full" disabled={isFull || change.isSubmitting}>
            <Plus className="mr-2 h-4 w-4" aria-hidden="true" />
            Add model
          </Button>
          {isFull && (
            <p className="text-xs text-muted-foreground">
              At most {matrix.max_models} models are compared at once; remove one to add another.
            </p>
          )}
        </form>
      )}
      <div>
        <p className="mb-2 text-xs font-bold uppercase tracking-wider text-muted-foreground">
          Models compared (max {matrix.max_models})
        </p>
        {matrix.models.length === 0 && <p className="text-sm text-muted-foreground">No model added yet.</p>}
        <ul className="flex flex-wrap gap-2">
          {matrix.models.map((model) => (
            <li
              key={model.model_id}
              className="inline-flex items-center gap-1 rounded-md bg-violet-100 px-2 py-1 text-xs font-bold uppercase text-violet-800"
            >
              {modelName(model)}
              {canEdit && (
                <button
                  type="button"
                  onClick={() => remove(model)}
                  className="rounded p-0.5 hover:bg-violet-200"
                  aria-label={`Remove ${modelName(model)}`}
                  disabled={change.isSubmitting}
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              )}
            </li>
          ))}
        </ul>
      </div>
      <div>
        <p className="mb-2 text-sm font-medium">Specification source</p>
        <p className="rounded-md bg-muted/60 p-3 text-sm text-muted-foreground">
          Internal spec database, or an uploaded OEM datasheet whose parameters the engineer confirms.{" "}
          <Link to="specifications" className="font-medium text-brand underline-offset-4 hover:underline">
            Review specifications
          </Link>
        </p>
      </div>
      {canEdit && (
        <RunComplianceButton matrix={matrix} isBusy={runCheck.isSubmitting} onRun={runCheck.submit} />
      )}
    </Card>
  );
}
