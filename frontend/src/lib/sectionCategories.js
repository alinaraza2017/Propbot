/** The five fixed section categories with the tab labels and badge tones of W-06/W-07 (FR-1.3). */
export const SECTION_CATEGORIES = Object.freeze([
  { value: "technical", label: "Technical Specs", tone: "violet" },
  { value: "commercial", label: "Commercial", tone: "blue" },
  { value: "presales", label: "Presales", tone: "gray" },
  { value: "financial", label: "Finance", tone: "green" },
  { value: "legal", label: "Legal", tone: "rose" },
]);

/** Looks up the display data of a category value. */
export function sectionCategory(value) {
  return SECTION_CATEGORIES.find((category) => category.value === value);
}
