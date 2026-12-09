import { useState } from "react";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Input } from "@/components/ui/Input";
import { useSubmit } from "@/hooks/useSubmit";

/**
 * "Edit value" of W-13: corrects an extracted parameter; the corrected value must be confirmed again.
 * Implements FR-3.2.
 * @param {{ parameter: object|null }} props
 */
export function EditParameterDialog({ parameter, onClose, onSave }) {
  const [form, setForm] = useState({ value: "", unit: "" });
  const { submit, isSubmitting, error, clearError } = useSubmit(onSave);
  const [editedKey, setEditedKey] = useState(null);

  if (parameter && editedKey !== parameter.key) {
    setEditedKey(parameter.key);
    setForm({ value: String(parameter.value), unit: parameter.unit ?? "" });
  }

  const close = () => {
    setEditedKey(null);
    clearError();
    onClose();
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit(parameter, form.value.trim(), form.unit.trim())) close();
  };

  return (
    <Dialog
      open={Boolean(parameter)}
      onOpenChange={(isOpen) => !isOpen && close()}
      title={`Edit value – ${parameter?.label ?? ""}`}
      description="Enter the value as written in the datasheet. Numbers need a unit (for example Gbps or W)."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <div className="grid gap-4 sm:grid-cols-[1fr_8rem]">
          <FormField id="parameter-value" label="Value">
            <Input
              id="parameter-value"
              value={form.value}
              onChange={(event) => setForm({ ...form, value: event.target.value })}
              maxLength={120}
              required
            />
          </FormField>
          <FormField id="parameter-unit" label="Unit">
            <Input
              id="parameter-unit"
              value={form.unit}
              onChange={(event) => setForm({ ...form, unit: event.target.value })}
              maxLength={20}
            />
          </FormField>
        </div>
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={close}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSubmitting}>
            Save value
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
