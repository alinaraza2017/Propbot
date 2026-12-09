import { Info } from "lucide-react";
import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { FormField } from "@/components/FormField";
import { LoadingState } from "@/components/LoadingState";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { useSubmit } from "@/hooks/useSubmit";
import { localDateAndTime } from "@/lib/dates";
import { PERMISSIONS } from "@/lib/permissions";

/** Form with date and time fields, prefilled from the confirmed date or the first candidate. */
function ClosingDateForm({ document, project, onConfirmed }) {
  const { api, can } = useAuth();
  const candidate = document.closing_date_candidates[0];
  const initial = project.closing_date ?? candidate?.value;
  const [value, setValue] = useState(
    initial ? localDateAndTime(initial, document.time_zone) : { date: "", time: "" },
  );
  const { submit, isSubmitting, error } = useSubmit(() =>
    api.rfp.setClosingDate(project.project_id, `${value.date}T${value.time}`),
  );
  const isComplete = value.date !== "" && value.time !== "";

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit()) onConfirmed();
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && <Alert tone="error">{error}</Alert>}
      <div className="grid gap-4 md:grid-cols-2">
        <FormField id="closingDate" label="Closing date *">
          <Input
            id="closingDate"
            type="date"
            value={value.date}
            onChange={(event) => setValue({ ...value, date: event.target.value })}
            required
          />
        </FormField>
        <FormField id="closingTime" label={`Closing time (${document.time_zone}) *`}>
          <Input
            id="closingTime"
            type="time"
            value={value.time}
            onChange={(event) => setValue({ ...value, time: event.target.value })}
            required
          />
        </FormField>
      </div>
      {!isComplete && <p className="text-sm text-red-700">Enter the closing date and time to proceed.</p>}
      {can(PERMISSIONS.EDIT_RFP_ANALYSIS) && (
        <Button type="submit" disabled={!isComplete || isSubmitting}>
          Confirm date
        </Button>
      )}
    </form>
  );
}

/**
 * W-08 Confirm Bid Closing Date: shows the date PropBot read from the RFP with its source text, or
 * asks for manual entry when none was found. Implements FR-1.9.
 */
export function ClosingDatePage() {
  const { project, reloadProject } = useProject();
  const { api } = useAuth();
  const navigate = useNavigate();
  const {
    data: document,
    error,
    isLoading,
    reload,
  } = useAsync(useCallback(() => api.rfp.document(project.project_id), [api, project.project_id]));

  if (error) return <ErrorState error={error} onRetry={reload} />;
  if (isLoading && !document) return <LoadingState />;

  const candidate = document.closing_date_candidates[0];
  const handleConfirmed = async () => {
    await reloadProject();
    navigate("../rfp");
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Confirm Bid Closing Date</h2>
        <p className="text-muted-foreground">
          PropBot reads the closing date and time from the parsed RFP. If it cannot find one, you enter it
          manually.
        </p>
      </div>
      <Card className={candidate ? "border-violet-200 p-6" : "border-amber-200 p-6"}>
        <div className="mb-4 flex items-center justify-between gap-3">
          <Badge tone={candidate ? "green" : "amber"}>
            {candidate ? "Detected automatically" : "Not detected"}
          </Badge>
          <p className="text-sm text-muted-foreground">{document.file_name}</p>
        </div>
        {candidate ? (
          <>
            <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
              Found in RFP text
            </p>
            <blockquote className="mb-5 mt-2 rounded-lg bg-muted p-4 text-sm">
              “{candidate.source}”
            </blockquote>
          </>
        ) : (
          <Alert tone="warning" className="mb-5">
            No closing date or time was found in the parsed text. <strong>Manual entry is required</strong>{" "}
            before you can continue.
          </Alert>
        )}
        <ClosingDateForm document={document} project={project} onConfirmed={handleConfirmed} />
      </Card>
      <Alert tone="info" icon={Info}>
        The confirmed closing date is shown on the projects dashboard with the days left until submission.
      </Alert>
    </div>
  );
}
