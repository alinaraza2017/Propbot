import { Timer } from "lucide-react";
import { useState } from "react";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { INVITABLE_ROLES, ROLE_LABELS } from "@/lib/roles";

const EMPTY_FORM = { name: "", email: "", role: "presales_engineer" };

/** W-37 Invite User: emails a 48-hour activation link to a new user. Implements FR-13.2. */
export function InviteUserDialog({ open, onOpenChange, onInvited }) {
  const { api } = useAuth();
  const [form, setForm] = useState(EMPTY_FORM);
  const { submit, isSubmitting, error, clearError } = useSubmit((fields) => api.users.invite(fields));

  const update = (field) => (event) => setForm({ ...form, [field]: event.target.value });

  const close = (isOpen) => {
    if (!isOpen) {
      setForm(EMPTY_FORM);
      clearError();
    }
    onOpenChange(isOpen);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    const result = await submit({ ...form, email: form.email.trim() });
    if (result) {
      onInvited(result);
      close(false);
    }
  };

  return (
    <Dialog
      open={open}
      onOpenChange={close}
      title="Invite User"
      description="An invitation email with an activation link will be sent to the user."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && <Alert tone="error">{error}</Alert>}
        <FormField id="invite-name" label="Full name">
          <Input id="invite-name" value={form.name} onChange={update("name")} maxLength={120} required />
        </FormField>
        <FormField id="invite-email" label="Email address">
          <Input id="invite-email" type="email" value={form.email} onChange={update("email")} required />
        </FormField>
        <FormField
          id="invite-role"
          label="Role"
          hint={`Roles: ${INVITABLE_ROLES.map((role) => ROLE_LABELS[role]).join(" · ")}`}
        >
          <Select id="invite-role" value={form.role} onChange={update("role")}>
            {INVITABLE_ROLES.map((role) => (
              <option key={role} value={role}>
                {ROLE_LABELS[role]}
              </option>
            ))}
          </Select>
        </FormField>
        <Alert tone="info" icon={Timer}>
          <strong>Link expires in 48 hours.</strong> The activation link is a time-limited token; after that
          you must send a new invitation.
        </Alert>
        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => close(false)}>
            Cancel
          </Button>
          <Button type="submit" disabled={isSubmitting}>
            Send Invitation
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
