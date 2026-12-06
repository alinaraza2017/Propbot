import { Badge } from "@/components/ui/Badge";
import { sectionCategory } from "@/lib/sectionCategories";

/** Category pill of a section or requirement (W-06, W-09). Implements FR-1.3. */
export function SectionCategoryBadge({ category }) {
  const display = sectionCategory(category);
  if (!display) return <span className="text-muted-foreground">—</span>;
  return <Badge tone={display.tone}>{display.value}</Badge>;
}
