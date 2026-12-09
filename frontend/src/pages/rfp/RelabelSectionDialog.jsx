import { useState } from "react";

import { SectionCategoryBadge } from "@/components/SectionCategoryBadge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Label } from "@/components/ui/Label";
import { Select } from "@/components/ui/Select";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { SECTION_CATEGORIES } from "@/lib/sectionCategories";

const EXCERPT_CHARS = 240;

/**
 * W-07 Re-label section: shows the auto-detected label and saves the engineer's correction.
 * Implements FR-1.8.
 */
export function RelabelSectionDialog({ projectId, section, onClose, onSaved }) {
  const { api } = useAuth();
  const [category, setCategory] = useState(section.category);
  const { submit, isSubmitting, error } = useSubmit(() =>
    api.rfp.relabel(projectId, section.section_id, category),
  );

  const handleSave = async () => {
    if (await submit()) onSaved();
  };

  return (
    <Dialog
      open
      onOpenChange={(open) => !open && onClose()}
      title="Re-label section"
      description="Correct a misclassified section. Applies to this section only."
    >
      <div className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <div className="rounded-lg bg-muted p-4 text-sm">
          <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
            {section.heading}
          </p>
          <p className="mt-1">
            “{section.text.slice(0, EXCERPT_CHARS)}
            {section.text.length > EXCERPT_CHARS ? "…" : ""}”
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <p className="mb-1.5 text-sm font-semibold">Current label (auto-detected)</p>
            <div className="flex h-10 items-center rounded-md border bg-muted px-3">
              <SectionCategoryBadge category={section.category} />
            </div>
          </div>
          <div>
            <Label htmlFor="newCategory">New label</Label>
            <Select id="newCategory" value={category} onChange={(event) => setCategory(event.target.value)}>
              {SECTION_CATEGORIES.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </Select>
          </div>
        </div>
        <p className="text-sm text-muted-foreground">
          The change is saved against your name and the section moves to the new tab.
        </p>
        <div className="flex justify-end gap-3">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={handleSave} disabled={isSubmitting || category === section.category}>
            Save re-label
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
