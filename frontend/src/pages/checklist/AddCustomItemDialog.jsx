import { useState } from "react";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { cn } from "@/lib/cn";
import { TEAM_LABELS } from "@/lib/teams";

const EMPTY_FORM = { document_name: "", is_mandatory: true, responsible_team: "presales", rfp_reference: "" };
const TYPE_OPTIONS = Object.freeze([
  { isMandatory: true, label: "Mandatory", activeStyle: "bg-rose-100 text-rose-700" },
  { isMandatory: false, label: "Optional", activeStyle: "bg-gray-200 text-gray-700" },
]);

/** W-12 Add Custom Checklist Item: a document the AI did not detect. Implements FR-2.7. */
export function AddCustomItemDialog({ open, onOpenChange, project, onAdded }) {
  const { api } = useAuth();
  const [form, setForm] = useState(EMPTY_FORM);
  const { submit, isSubmitting, error, clearError } = useSubmit((item) =>
    api.checklist.addCustom(project.project_id, item),
  );

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const close = (isOpen) => {
    if (!isOpen) {
      setForm(EMPTY_FORM);
      clearError();
    }
    onOpenChange(isOpen);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const reference = form.rfp_reference.trim();
    const checklist = await submit({
      ...form,
      document_name: form.document_name.trim(),
      rfp_reference: reference || null,
    });
    if (checklist) {
      onAdded(checklist);
      close(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={close}
      title="Add Custom Checklist Item"
      description={`Add a requirement the system did not detect automatically in the RFP. The item joins the checklist for ${project.name}.`}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <FormField id="custom-item-name" label="Document name">
          <Input
            id="custom-item-name"
            value={form.document_name}
            onChange={update("document_name")}
            maxLength={255}
            required
          />
        </FormField>
        <div className="grid gap-4 sm:grid-cols-2">
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Type</legend>
            <div className="flex gap-2">
              {TYPE_OPTIONS.map((option) => (
                <button
                  key={option.label}
                  type="button"
                  aria-pressed={form.is_mandatory === option.isMandatory}
                  onClick={() => setForm({ ...form, is_mandatory: option.isMandatory })}
                  className={cn(
                    "rounded-md px-4 py-2 text-xs font-bold uppercase tracking-wide",
                    form.is_mandatory === option.isMandatory
                      ? option.activeStyle
                      : "bg-muted text-muted-foreground",
                  )}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </fieldset>
          <FormField id="custom-item-team" label="Responsible team">
            <Select id="custom-item-team" value={form.responsible_team} onChange={update("responsible_team")}>
              {Object.entries(TEAM_LABELS).map(([team, label]) => (
                <option key={team} value={team}>
                  {label}
                </option>
              ))}
            </Select>
          </FormField>
        </div>
        <FormField id="custom-item-reference" label="RFP reference (optional)">
          <Input
            id="custom-item-reference"
            value={form.rfp_reference}
            onChange={update("rfp_reference")}
            maxLength={500}
          />
        </FormField>
        <Alert tone="info">
          The item will be marked <strong>Custom</strong> and start as <strong>Missing</strong> until a
          document is uploaded or it is marked collected.
        </Alert>
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => close(false)}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSubmitting}>
            Add to Checklist
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
