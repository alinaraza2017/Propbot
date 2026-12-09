import { Pencil } from "lucide-react";

import { SectionCategoryBadge } from "@/components/SectionCategoryBadge";
import { DataTable } from "@/components/ui/DataTable";

const EXCERPT_CHARS = 220;

/**
 * Sections of one category with excerpt, entities and category badge (W-06). The badge opens the
 * re-label dialog when `onRelabel` is given. Implements FR-1.3, FR-1.4, FR-1.8.
 */
export function SectionTable({ sections, onRelabel }) {
  const columns = [
    {
      key: "section",
      header: "Section",
      className: "w-56 font-semibold",
      render: (section) => section.heading,
    },
    {
      key: "excerpt",
      header: "Excerpt",
      render: (section) => (
        <>
          <p>
            {section.text.slice(0, EXCERPT_CHARS)}
            {section.text.length > EXCERPT_CHARS ? "…" : ""}
          </p>
          {section.entities.length > 0 && (
            <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Extracted entities">
              {section.entities.map((entity) => (
                <li
                  key={`${entity.entity_type}-${entity.value}-${entity.quantity}`}
                  className="rounded bg-muted px-2 py-0.5 text-xs"
                  title={entity.entity_type}
                >
                  {entity.quantity ? `${entity.quantity} × ` : ""}
                  {entity.value}
                </li>
              ))}
            </ul>
          )}
        </>
      ),
    },
    {
      key: "category",
      header: "Category",
      className: "w-40",
      render: (section) =>
        onRelabel ? (
          <button
            type="button"
            onClick={() => onRelabel(section)}
            className="inline-flex items-center gap-1.5"
            aria-label={`Re-label ${section.heading}`}
          >
            <SectionCategoryBadge category={section.category} />
            <Pencil className="h-3 w-3 text-muted-foreground" aria-hidden="true" />
          </button>
        ) : (
          <SectionCategoryBadge category={section.category} />
        ),
    },
  ];
  return (
    <DataTable
      columns={columns}
      rows={sections}
      rowKey={(section) => section.section_id}
      emptyText="No sections in this category."
    />
  );
}
