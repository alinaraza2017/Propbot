import { useCallback, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ErrorState } from "@/components/ErrorState";
import { LoadingState } from "@/components/LoadingState";
import { PasswordForm } from "@/components/PasswordForm";
import { Alert } from "@/components/ui/Alert";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { AuthLayout } from "@/layouts/AuthLayout";

/** W-04 Activate Account: an invited user sets the first password within 48 hours. Implements FR-13.2. */
export function ActivateAccountPage() {
  const { api } = useAuth();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [confirmation, setConfirmation] = useState(null);
  const invitation = useAsync(useCallback(() => api.auth.invitation(token), [api, token]));
  const { submit, isSubmitting, error } = useSubmit((password) => api.auth.activate(token, password));

  const handleSubmit = async (password) => {
    const result = await submit(password);
    if (result) setConfirmation(result.message);
  };

  const subtitle = invitation.data
    ? `${invitation.data.name}, you have been invited to the ${invitation.data.organisation_name} workspace.`
    : "Set your password to finish activating your account.";

  const content = () => {
    if (invitation.isLoading) return <LoadingState message="Checking your invitation…" />;
    if (invitation.error) return <ErrorState error={invitation.error} />;
    if (confirmation)
      return (
        <div className="space-y-5">
          <Alert tone="success">{confirmation}</Alert>
          <Link to="/login" className="block text-center text-sm font-semibold text-brand hover:underline">
            Go to sign in
          </Link>
        </div>
      );
    return (
      <div className="space-y-5">
        <p className="rounded-md bg-muted px-3 py-2 text-sm">
          Account: <span className="font-semibold">{invitation.data.email}</span>
        </p>
        <PasswordForm
          submitLabel="Activate account"
          onSubmit={handleSubmit}
          isSubmitting={isSubmitting}
          serverError={error}
        />
        <p className="text-xs text-muted-foreground">
          The invitation link expires 48 hours after it was sent.
        </p>
      </div>
    );
  };

  return (
    <AuthLayout title="Activate account" subtitle={subtitle}>
      {content()}
    </AuthLayout>
  );
}
