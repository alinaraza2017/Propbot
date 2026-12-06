import { Database, FolderClosed, Layers } from "lucide-react";
import { useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { FormField } from "@/components/FormField";
import { PageHeader } from "@/components/PageHeader";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";

const ISOLATION_POINTS = [
  { icon: Database, title: "PostgreSQL", text: "organisations row; all queries filtered by org_id" },
  { icon: Layers, title: "ChromaDB", text: "Dedicated collection per org_id" },
  { icon: FolderClosed, title: "File storage", text: "Paths prefixed with /org_id/" },
];

/**
 * W-35 Create Company Workspace: name, logo and initial Org Admin; storage is isolated by org_id.
 * Implements FR-12.1, FR-12.2.
 */
export function CreateWorkspacePage() {
  const { api } = useAuth();
  const navigate = useNavigate();
  const logoInput = useRef(null);
  const [form, setForm] = useState({ name: "", adminName: "", adminEmail: "", logo: null });
  const { submit, isSubmitting, error } = useSubmit((fields) => api.organisations.create(fields));

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit(form)) navigate("/organisations");
  };

  return (
    <>
      <PageHeader
        breadcrumb={["Platform", "Organisations", "Create"]}
        title="Create Company Workspace"
        subtitle="Set up a new company with its own isolated workspace and initial admin."
      />
      <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
        <Card className="p-6">
          <form onSubmit={handleSubmit} className="space-y-5">
            {error && <Alert tone="error">{error}</Alert>}
            <h2 className="text-lg font-bold">Company details</h2>
            <FormField id="name" label="Company name">
              <Input id="name" value={form.name} onChange={update("name")} maxLength={120} required />
            </FormField>
            <div>
              <p className="mb-1.5 text-sm font-semibold">Company logo</p>
              <div className="flex items-center gap-4">
                <span className="flex h-14 w-14 items-center justify-center rounded-lg bg-violet-100 text-lg font-bold text-brand">
                  {form.name[0]?.toUpperCase() ?? "?"}
                </span>
                <div className="flex-1 text-sm">
                  <p className="font-semibold">{form.logo?.name ?? "No logo selected"}</p>
                  <p className="text-muted-foreground">PNG or JPG, shown in the workspace header.</p>
                </div>
                <input
                  ref={logoInput}
                  type="file"
                  accept=".png,.jpg,.jpeg"
                  className="hidden"
                  aria-label="Company logo"
                  onChange={(event) => setForm({ ...form, logo: event.target.files[0] ?? null })}
                />
                <Button
                  type="button"
                  variant="brandOutline"
                  size="sm"
                  onClick={() => logoInput.current.click()}
                >
                  Upload Logo
                </Button>
              </div>
            </div>
            <h2 className="pt-2 text-lg font-bold">Initial admin user</h2>
            <div className="grid gap-4 md:grid-cols-2">
              <FormField id="adminName" label="Full name">
                <Input
                  id="adminName"
                  value={form.adminName}
                  onChange={update("adminName")}
                  maxLength={120}
                  required
                />
              </FormField>
              <FormField id="adminEmail" label="Email">
                <Input
                  id="adminEmail"
                  type="email"
                  value={form.adminEmail}
                  onChange={update("adminEmail")}
                  required
                />
              </FormField>
            </div>
            <p className="text-sm text-muted-foreground">
              The admin receives an invitation email and is created with the Org Admin role.
            </p>
            <div className="flex justify-end gap-3 border-t pt-5">
              <Button variant="outline" asChild>
                <Link to="/organisations">Cancel</Link>
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                Create Workspace
              </Button>
            </div>
          </form>
        </Card>
        <Card className="h-fit p-6">
          <h2 className="text-lg font-bold">Data isolation</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Everything for this company is scoped by its <strong>org_id</strong>. No other company can see it.
          </p>
          <ul className="mt-4 space-y-4">
            {ISOLATION_POINTS.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex gap-3 text-sm">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-violet-100 text-brand">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
                <span>
                  <span className="block font-semibold">{title}</span>
                  <span className="text-muted-foreground">{text}</span>
                </span>
              </li>
            ))}
          </ul>
          <Alert tone="info" className="mt-4">
            org_id is generated automatically when the workspace is created.
          </Alert>
        </Card>
      </div>
    </>
  );
}
