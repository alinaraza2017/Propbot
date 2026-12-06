import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { FormField } from "@/components/FormField";
import { RoleBadge } from "@/components/RoleBadge";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";
import { ROLE_LABELS } from "@/lib/roles";
import { AuthLayout } from "@/layouts/AuthLayout";

/** W-01 Login: email and password sign-in with a 24-hour session. Implements FR-13.1, FR-13.4. */
export function LoginPage() {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { submit, isSubmitting, error } = useSubmit(signIn);

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (await submit(email.trim(), password)) navigate("/", { replace: true });
  };

  const roles = (
    <div className="rounded-xl border bg-card p-5 text-sm shadow-sm">
      <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
        Role-based access · five fixed roles
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        {Object.keys(ROLE_LABELS).map((role) => (
          <RoleBadge key={role} role={role} />
        ))}
      </div>
      <p className="mt-3 text-muted-foreground">
        Your role is assigned by your Org Admin and decides which screens you see after sign-in. Accounts are
        created by invitation only.
      </p>
    </div>
  );

  return (
    <AuthLayout title="Sign in" subtitle="Use your company account to continue." footer={roles}>
      <form onSubmit={handleSubmit} className="space-y-5">
        {error && <Alert tone="error">{error}</Alert>}
        <FormField id="email" label="Email address">
          <Input
            id="email"
            type="email"
            autoComplete="username"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </FormField>
        <FormField id="password" label="Password">
          <Input
            id="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </FormField>
        <p className="text-sm text-muted-foreground">
          Session stays active for 24 hours, then you sign in again.
        </p>
        <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
          Sign in
        </Button>
        <p className="text-center">
          <Link to="/forgot-password" className="text-sm font-semibold text-brand hover:underline">
            Forgot password?
          </Link>
        </p>
      </form>
    </AuthLayout>
  );
}
