import { useState } from "react";

import { ComplianceRatingBadge } from "@/components/ComplianceRatingBadge";
import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Select } from "@/components/ui/Select";
import { useSubmit } from "@/hooks/useSubmit";
import { RATING_CODES, RATINGS } from "@/lib/complianceRatings";
import { modelName } from "@/lib/complianceReadiness";

/**
 * W-15 Override Compliance Rating: new rating and the mandatory justification note, which is recorded in
 * the audit log. Implements FR-3.6.
 * @param {{ target: { requirement: object, model: object, cell: object }|null }} props
 */
export function OverrideRatingDialog({ target, onClose, onSave }) {
  const [rating, setRating] = useState("PC");
  const [justification, setJustification] = useState("");
  const { submit, isSubmitting, error, clearError } = useSubmit(onSave);

  const close = () => {
    setRating("PC");
    setJustification("");
    clearError();
    onClose();
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit(target.cell, rating, justification.trim())) close();
  };

  return (
    <Dialog
      open={Boolean(target)}
      onOpenChange={(isOpen) => !isOpen && close()}
      title="Override Compliance Rating"
    >
      {target && (
        <form onSubmit={handleSubmit} className="space-y-4">
          {error && <Alert tone="error">{error}</Alert>}
          <div className="space-y-2 rounded-lg bg-muted/60 p-4 text-sm">
            <p>
              <strong>{target.requirement.req_code}</strong> · Requirement: {target.requirement.text}
            </p>
            <p>Proposed model: {modelName(target.model)}</p>
            <p className="flex items-center gap-2">
              Current rating: <ComplianceRatingBadge rating={target.cell.rating} /> → New rating:{" "}
              <ComplianceRatingBadge rating={rating} />
            </p>
          </div>
          <FormField id="override-rating" label="New rating">
            <Select id="override-rating" value={rating} onChange={(event) => setRating(event.target.value)}>
              {RATING_CODES.map((code) => (
                <option key={code} value={code}>
                  {code} — {RATINGS[code].label}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField
            id="override-justification"
            label="Justification note (required)"
            hint="A justification note is mandatory for every override and is recorded in the audit log with your name and time."
          >
            <textarea
              id="override-justification"
              value={justification}
              onChange={(event) => setJustification(event.target.value)}
              maxLength={2000}
              rows={4}
              required
              className="w-full rounded-md border border-input bg-muted/60 p-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            />
          </FormField>
          <div className="flex justify-end gap-3">
            <Button type="button" variant="outline" onClick={close}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSubmitting || !justification.trim()}>
              Save Override
            </Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
