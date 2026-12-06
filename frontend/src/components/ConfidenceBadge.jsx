import { Badge } from "@/components/ui/Badge";

const CONFIDENCE = Object.freeze({
  confident: { label: "Confident", tone: "green" },
  needs_review: { label: "Needs review", tone: "amber" },
});

/** Confident / Needs review pill of an extracted value or evidence passage (W-13, W-14). Implements FR-3.2, FR-3.10. */
export function ConfidenceBadge({ needsReview }) {
  const { label, tone } = CONFIDENCE[needsReview ? "needs_review" : "confident"];
  return <Badge tone={tone}>{label}</Badge>;
}
