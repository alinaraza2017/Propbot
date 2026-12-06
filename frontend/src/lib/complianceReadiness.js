/**
 * Why the compliance check cannot run yet, or null when it can. The server enforces the same rules;
 * this only explains the disabled button (Section 2.8.1). Implements FR-3.2, FR-3.8.
 */
export function runBlocker(matrix) {
  if (matrix.models.length === 0) return "Add at least one proposed model.";
  const unconfirmed = matrix.models.filter((model) => !model.spec_confirmed);
  if (unconfirmed.length > 0) {
    const names = unconfirmed.map((model) => `${model.vendor} ${model.model_number}`).join(", ");
    return `Confirm the specification of ${names} first.`;
  }
  if (matrix.accepted_requirement_count === 0)
    return "Accept at least one requirement in the registry first.";
  return null;
}

/** "Vendor Model" display name of a proposed model. */
export function modelName(model) {
  return `${model.vendor} ${model.model_number}`;
}
