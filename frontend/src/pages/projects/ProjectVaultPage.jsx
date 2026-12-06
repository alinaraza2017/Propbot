import { FileText, Folder, FolderOpen, HardDrive } from "lucide-react";
import { useCallback, useState } from "react";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { Alert } from "@/components/ui/Alert";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DataTable } from "@/components/ui/DataTable";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useProject } from "@/hooks/useProject";
import { saveBlob } from "@/lib/download";
import { formatDateTime, formatFileSize } from "@/lib/format";
import { cn } from "@/lib/cn";

/**
 * W-26 Project Vault Folder View: the permanent /RFP, /Drafts, /Approved and /Submission folders
 * of the project on the company server. Implements FR-9.1, FR-9.2, FR-9.5.
 */
export function ProjectVaultPage() {
  const { api } = useAuth();
  const { project } = useProject();
  const [folder, setFolder] = useState("RFP");
  const [downloadError, setDownloadError] = useState(null);
  const overview = useAsync(
    useCallback(() => api.vault.overview(project.project_id), [api, project.project_id]),
  );
  const files = useAsync(
    useCallback(() => api.vault.files(project.project_id, folder), [api, project.project_id, folder]),
  );

  const download = async (fileName) => {
    setDownloadError(null);
    try {
      saveBlob(await api.vault.download(project.project_id, folder, fileName), fileName);
    } catch (error) {
      setDownloadError(error.message);
    }
  };

  const columns = [
    {
      key: "file",
      header: "File",
      render: (file) => (
        <button
          type="button"
          onClick={() => download(file.name)}
          className="flex items-center gap-2 text-left font-semibold hover:underline"
        >
          <FileText className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          {file.name}
        </button>
      ),
    },
    { key: "size", header: "Size", render: (file) => formatFileSize(file.size_bytes) },
    { key: "saved", header: "Saved", render: (file) => formatDateTime(file.saved_at) },
  ];

  if (overview.error) return <ErrorState error={overview.error} onRetry={overview.reload} />;
  if (!overview.data) return <LoadingState />;

  return (
    <>
      <Card className="mb-6 flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-center gap-4">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-violet-100 text-brand">
            <HardDrive className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Server path</p>
            <p className="font-mono">{overview.data.server_path}</p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          Paths are scoped by org_id / project_id · all storage writes go to local server paths
          <Badge tone="green">Stored on company server</Badge>
        </div>
      </Card>
      {downloadError && (
        <Alert tone="error" className="mb-4">
          {downloadError}
        </Alert>
      )}
      <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
        <Card className="h-fit p-5">
          <p className="mb-3 text-xs font-bold uppercase tracking-wider text-muted-foreground">Folders</p>
          <ul className="space-y-1">
            {overview.data.folders.map((entry) => {
              const isSelected = entry.folder === folder;
              const Icon = isSelected ? FolderOpen : Folder;
              return (
                <li key={entry.folder}>
                  <button
                    type="button"
                    onClick={() => setFolder(entry.folder)}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-md px-3 py-2 text-left font-semibold",
                      isSelected ? "bg-violet-100 text-brand" : "hover:bg-accent",
                    )}
                  >
                    <Icon className="h-4 w-4 text-amber-500" aria-hidden="true" />/{entry.folder}
                    <span className="ml-auto rounded bg-muted px-2 text-xs">{entry.file_count}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
        <Card>
          <div className="flex items-center justify-between border-b p-5">
            <h2 className="text-xl font-bold">/{folder}</h2>
            <p className="text-sm text-muted-foreground">{files.data?.length ?? 0} files</p>
          </div>
          {files.error && <ErrorState error={files.error} onRetry={files.reload} />}
          {files.data && (
            <DataTable
              columns={columns}
              rows={files.data}
              rowKey={(file) => file.name}
              emptyText="This folder is empty."
            />
          )}
        </Card>
      </div>
      <Card className="mt-6 p-5">
        <h2 className="text-lg font-bold">Automatic saving</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Every upload or export is filed into the correct folder without any manual step: the uploaded RFP
          goes to /RFP, generated drafts and datasheets to /Drafts.
        </p>
      </Card>
    </>
  );
}
