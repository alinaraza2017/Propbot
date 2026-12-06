import { RotateCw } from "lucide-react";
import { useCallback, useState } from "react";
import { Link } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { ParseProgressCard } from "@/components/ParseProgressCard";
import { SectionTable } from "@/components/SectionTable";
import { SummaryCard } from "@/components/SummaryCard";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { usePolling } from "@/hooks/usePolling";
import { useProject } from "@/hooks/useProject";
import { useSubmit } from "@/hooks/useSubmit";
import { cn } from "@/lib/cn";
import { formatDateTimeIn } from "@/lib/format";
import { isParsing } from "@/lib/parseStatus";
import { PERMISSIONS } from "@/lib/permissions";
import { SECTION_CATEGORIES } from "@/lib/sectionCategories";
import { RelabelSectionDialog } from "@/pages/rfp/RelabelSectionDialog";

const POLL_INTERVAL_MS = 2000;
const UNRECOGNISED_FORMAT_NOTICE = "Client format not recognised — please review the classification";

/** Loads the RFP and, once sections exist, its sections and requirements. */
function useRfpAnalysis(projectId) {
  const { api } = useAuth();
  return useAsync(
    useCallback(async () => {
      const document = await api.rfp.document(projectId);
      const hasSections = document.classified_at !== null && document.parse_status !== "parsing";
      const [sections, requirements] = await Promise.all([
        hasSections ? api.rfp.sections(projectId) : [],
        document.parse_status === "extracted" ? api.requirements.list(projectId) : [],
      ]);
      return { document, sections, requirements };
    }, [api, projectId]),
  );
}

/** Closing-date summary card: confirmed date, detected candidate or manual entry (FR-1.9). */
function ClosingDateCard({ project, document }) {
  const candidate = document.closing_date_candidates[0];
  const value = project.closing_date
    ? formatDateTimeIn(project.closing_date, document.time_zone)
    : candidate
      ? formatDateTimeIn(candidate.value, document.time_zone)
      : "Not detected";
  const label = project.closing_date ? "Bid closing date" : "Bid closing date (extracted)";
  return (
    <SummaryCard label={label} value={value} className="border-violet-200">
      <div className="flex flex-wrap items-center gap-2">
        {project.closing_date ? (
          <Badge tone="green">Confirmed</Badge>
        ) : (
          <Badge tone={candidate ? "green" : "amber"}>{candidate ? "Detected" : "Enter manually"}</Badge>
        )}
        <Link to="../closing-date" className="font-semibold text-brand hover:underline">
          {project.closing_date ? "Change" : "Confirm"} ›
        </Link>
      </div>
    </SummaryCard>
  );
}

/**
 * W-06 RFP Upload & Parsing (after upload): progress while the server parses (USE-4), the parse
 * summary, the sections per category tab with re-labelling (W-07) and the W-10 retry on failure.
 * Implements FR-1.3-FR-1.10, REL-5, USE-4.
 */
export function RfpAnalysisPage() {
  const { project } = useProject();
  const { api, can } = useAuth();
  const { data, error, isLoading, reload } = useRfpAnalysis(project.project_id);
  const [activeCategory, setActiveCategory] = useState(SECTION_CATEGORIES[0].value);
  const [relabelled, setRelabelled] = useState(null);
  const retry = useSubmit(() => api.rfp.retry(project.project_id));
  const canEdit = can(PERMISSIONS.EDIT_RFP_ANALYSIS);

  usePolling(reload, Boolean(data && isParsing(data.document.parse_status)), POLL_INTERVAL_MS);

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !data) return <LoadingState />;

  const { document, sections, requirements } = data;
  const needsReview = requirements.filter((requirement) => requirement.status === "proposed").length;

  const handleRetry = async () => {
    if (await retry.submit()) reload();
  };

  return (
    <div className="space-y-6">
      <ParseProgressCard document={document} />
      {retry.error && <Alert tone="error">{retry.error}</Alert>}
      {document.parse_status === "failed" && (
        <Alert
          tone="warning"
          action={
            canEdit && (
              <Button onClick={handleRetry} disabled={retry.isSubmitting}>
                <RotateCw className="h-4 w-4" /> Retry parsing
              </Button>
            )
          }
        >
          <p className="font-bold">{document.file_name} · Parsing did not finish</p>
          <p>{document.parse_error} Your upload is kept.</p>
        </Alert>
      )}
      {document.classified_at && !document.is_client_format_recognised && (
        <Alert tone="warning">{UNRECOGNISED_FORMAT_NOTICE}</Alert>
      )}
      {document.parse_status === "extracted" && (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <SummaryCard
            label="Client format"
            value={document.is_client_format_recognised ? document.client_format : "Generic"}
          >
            {document.is_client_format_recognised
              ? "Matched to client dictionary"
              : "Generic parsing rules applied"}
          </SummaryCard>
          <SummaryCard
            label="Delivery scope"
            value={
              document.delivery_scope.map((scope) => scope[0].toUpperCase() + scope.slice(1)).join(" · ") ||
              "None detected"
            }
          >
            Keyword + dependency parsing
          </SummaryCard>
          <ClosingDateCard project={project} document={document} />
          <SummaryCard label="Requirements registered" value={`${requirements.length} extracted`}>
            {needsReview} need review
          </SummaryCard>
        </div>
      )}
      {sections.length > 0 && (
        <Card>
          <div
            className="flex flex-wrap items-center gap-1 border-b px-5"
            role="tablist"
            aria-label="Section categories"
          >
            {SECTION_CATEGORIES.map((category) => (
              <button
                key={category.value}
                type="button"
                role="tab"
                aria-selected={activeCategory === category.value}
                onClick={() => setActiveCategory(category.value)}
                className={cn(
                  "-mb-px border-b-2 px-4 py-3 text-sm font-semibold",
                  activeCategory === category.value
                    ? "border-primary text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground",
                )}
              >
                {category.label} ({sections.filter((section) => section.category === category.value).length})
              </button>
            ))}
            <Link
              to="../requirements"
              className="ml-auto px-4 py-3 text-sm font-semibold text-brand hover:underline"
            >
              Requirement Registry ›
            </Link>
          </div>
          <SectionTable
            sections={sections.filter((section) => section.category === activeCategory)}
            onRelabel={canEdit ? setRelabelled : null}
          />
          <p className="border-t px-5 py-3 text-sm text-muted-foreground">
            Misclassified? Click a category badge to <strong>re-label</strong> a section. Every requirement
            receives a unique ID in the project-scoped registry.
          </p>
        </Card>
      )}
      {relabelled && (
        <RelabelSectionDialog
          projectId={project.project_id}
          section={relabelled}
          onClose={() => setRelabelled(null)}
          onSaved={() => {
            setRelabelled(null);
            reload();
          }}
        />
      )}
    </div>
  );
}
