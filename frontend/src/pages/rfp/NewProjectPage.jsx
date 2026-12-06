import { FileText, X } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { FileDropZone } from "@/components/FileDropZone";
import { FormField } from "@/components/FormField";
import { PageHeader } from "@/components/PageHeader";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";
import { formatFileSize } from "@/lib/format";

const RFP_EXTENSIONS = ".pdf,.docx";

/**
 * W-06 / W-10 New project: the engineer names the bid and uploads its RFP; a rejected file is listed
 * with the server's reason and nothing is stored. Implements FR-1.1, SEC-9.
 */
export function NewProjectPage() {
  const { api } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ projectName: "", telecomClient: "", file: null });
  const [rejections, setRejections] = useState([]);
  const [isUploading, setIsUploading] = useState(false);

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const handleSubmit = async (event) => {
    event.preventDefault();
    setIsUploading(true);
    try {
      const document = await api.rfp.upload({
        project_name: form.projectName,
        telecom_client: form.telecomClient,
        file: form.file,
      });
      navigate(`/projects/${document.project_id}/rfp`);
    } catch (error) {
      setRejections([
        { id: crypto.randomUUID(), fileName: form.file.name, message: error.message },
        ...rejections,
      ]);
      setForm({ ...form, file: null });
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <>
      <PageHeader
        breadcrumb={["Projects", "New project"]}
        title="RFP Upload & Parsing"
        subtitle="Upload the client RFP. PropBot extracts, classifies and registers every requirement automatically."
      />
      <Card className="p-6">
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid gap-4 md:grid-cols-2">
            <FormField id="projectName" label="Project name">
              <Input
                id="projectName"
                value={form.projectName}
                onChange={update("projectName")}
                maxLength={200}
                required
              />
            </FormField>
            <FormField id="telecomClient" label="Telecom company">
              <Input
                id="telecomClient"
                value={form.telecomClient}
                onChange={update("telecomClient")}
                maxLength={120}
                required
              />
            </FormField>
          </div>
          <FileDropZone
            title="Drag & Drop RFP Document"
            hint="Supports .pdf and .docx only · Max 50 MB"
            accept={RFP_EXTENSIONS}
            onFile={(file) => setForm({ ...form, file })}
          >
            {form.file && (
              <p className="mt-4 flex items-center gap-2 text-sm">
                <FileText className="h-4 w-4 text-brand" aria-hidden="true" />
                <span className="font-semibold">{form.file.name}</span>
                <span className="text-muted-foreground">{formatFileSize(form.file.size)}</span>
              </p>
            )}
          </FileDropZone>
          <div className="flex justify-end">
            <Button type="submit" disabled={!form.file || isUploading}>
              {isUploading ? "Uploading…" : "Upload and parse"}
            </Button>
          </div>
        </form>
      </Card>
      <div className="mt-6 space-y-3">
        {rejections.map((rejection) => (
          <Alert
            key={rejection.id}
            tone="error"
            icon={X}
            action={
              <Button
                variant="outline"
                size="sm"
                onClick={() => setRejections(rejections.filter((item) => item.id !== rejection.id))}
              >
                Remove
              </Button>
            }
          >
            <p className="font-bold">{rejection.fileName} · Not accepted</p>
            <p>{rejection.message}</p>
          </Alert>
        ))}
      </div>
    </>
  );
}
