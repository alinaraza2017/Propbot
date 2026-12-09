import { FileText } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { PARSE_STATUSES, secondsBetween } from "@/lib/parseStatus";

/** Text under the progress bar for each processing state (FR-1.7). */
function progressText(document) {
  const classifiedSeconds = secondsBetween(document.uploaded_at, document.classified_at);
  const extractedSeconds = secondsBetween(document.uploaded_at, document.extracted_at);
  const texts = {
    uploaded: "Waiting to start…",
    parsing: `Extracting text and classifying sections (target: under ${document.classified_target_seconds} s)…`,
    classified: `Sections classified in ${classifiedSeconds} s. Extracting entities and requirements (target: under ${document.extracted_target_seconds} s)…`,
    extracted: `Sections classified in ${classifiedSeconds} s (target: under ${document.classified_target_seconds} s) · fully parsed in ${extractedSeconds} s · Client format: ${document.is_client_format_recognised ? document.client_format : "generic rules"}`,
    failed: document.parse_error,
  };
  return texts[document.parse_status];
}

/** Uploaded file with its parsing state and a progress bar (W-06). Implements FR-1.7, USE-4. */
export function ParseProgressCard({ document }) {
  const status = PARSE_STATUSES[document.parse_status];
  return (
    <div className="rounded-xl border bg-card p-5 shadow-sm">
      <div className="flex flex-wrap items-center gap-3">
        <FileText className="h-5 w-5 text-brand" aria-hidden="true" />
        <p className="font-bold">{document.file_name}</p>
        {document.page_count && (
          <p className="text-sm text-muted-foreground">
            {document.page_count} {document.page_count === 1 ? "page" : "pages"}
          </p>
        )}
        <Badge tone={status.tone} className="ml-auto">
          {status.label}
        </Badge>
      </div>
      <div
        className="mt-3 h-2 overflow-hidden rounded-full bg-muted"
        role="progressbar"
        aria-valuenow={status.progress}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Parsing progress"
      >
        <div
          className={
            document.parse_status === "failed" ? "h-full bg-amber-500" : "h-full bg-primary transition-all"
          }
          style={{ width: `${status.progress}%` }}
        />
      </div>
      <p className="mt-3 text-sm text-muted-foreground">{progressText(document)}</p>
    </div>
  );
}
