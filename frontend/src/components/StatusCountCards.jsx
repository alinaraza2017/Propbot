import { CheckCircle2, PlayCircle, Send, XCircle } from "lucide-react";

import { ProjectStatusBadge } from "@/components/ProjectStatusBadge";
import { Card } from "@/components/ui/Card";

const CARDS = [
  { status: "active", label: "Active projects", icon: PlayCircle, style: "bg-violet-100 text-violet-700" },
  { status: "submitted", label: "Submitted", icon: Send, style: "bg-blue-100 text-blue-700" },
  { status: "won", label: "Won", icon: CheckCircle2, style: "bg-green-100 text-green-700" },
  { status: "lost", label: "Lost", icon: XCircle, style: "bg-red-100 text-red-700" },
];

/** Number of the organisation's projects per status (W-05, W-25; FR-9.6). */
export function StatusCountCards({ projects }) {
  return (
    <div className="mb-6 grid gap-6 sm:grid-cols-2 xl:grid-cols-4">
      {CARDS.map(({ status, label, icon: Icon, style }) => (
        <Card key={status} className="p-6">
          <div className="flex items-start justify-between">
            <span className={`flex h-10 w-10 items-center justify-center rounded-lg ${style}`}>
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <ProjectStatusBadge status={status} />
          </div>
          <p className="mt-4 text-sm text-muted-foreground">{label}</p>
          <p className="text-4xl font-extrabold">
            {projects.filter((project) => project.status === status).length}
          </p>
        </Card>
      ))}
    </div>
  );
}
