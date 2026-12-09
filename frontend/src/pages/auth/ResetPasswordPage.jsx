import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { PasswordForm } from "@/components/PasswordForm";
import { Alert } from "@/components/ui/Alert";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { AuthLayout } from "@/layouts/AuthLayout";

/** W-03 Reset Password: sets a new password from the signed 1-hour link. Implements FR-13.6. */
export function ResetPasswordPage() {
  const { api } = useAuth();
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [confirmation, setConfirmation] = useState(null);
  const { submit, isSubmitting, error } = useSubmit((password) => api.auth.resetPassword(token, password));

  const handleSubmit = async (password) => {
    const result = await submit(password);
    if (result) setConfirmation(result.message);
  };

  return (
    <AuthLayout title="Reset password" subtitle="Choose a new password for your account.">
      {confirmation ? (
        <div className="space-y-5">
          <Alert tone="success">{confirmation}</Alert>
          <Link to="/login" className="block text-center text-sm font-semibold text-brand hover:underline">
            Go to sign in
          </Link>
        </div>
      ) : (
        <PasswordForm
          submitLabel="Set new password"
          onSubmit={handleSubmit}
          isSubmitting={isSubmitting}
          serverError={error}
        />
      )}
    </AuthLayout>
  );
}
