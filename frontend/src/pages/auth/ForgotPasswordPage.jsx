import { useState } from "react";
import { Link } from "react-router-dom";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { AuthLayout } from "@/layouts/AuthLayout";

/** W-02 Forgot Password: requests a signed reset link valid for 1 hour. Implements FR-13.6. */
export function ForgotPasswordPage() {
  const { api } = useAuth();
  const [email, setEmail] = useState("");
  const [confirmation, setConfirmation] = useState(null);
  const { submit, isSubmitting, error } = useSubmit((address) => api.auth.requestPasswordReset(address));

  const handleSubmit = async (event) => {
    event.preventDefault();
    const result = await submit(email.trim());
    if (result) setConfirmation(result.message);
  };

  return (
    <AuthLayout title="Forgot password" subtitle="We will email you a link to set a new password.">
      <form onSubmit={handleSubmit} className="space-y-5">
        {error && <Alert tone="error">{error}</Alert>}
        {confirmation && <Alert tone="success">{confirmation}</Alert>}
        <FormField id="email" label="Email address" hint="The reset link expires after 1 hour.">
          <Input
            id="email"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </FormField>
        <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
          Send reset link
        </Button>
        <p className="text-center">
          <Link to="/login" className="text-sm font-semibold text-brand hover:underline">
            Back to sign in
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
