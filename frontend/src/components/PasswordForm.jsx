import { useState } from "react";

import { FormField } from "@/components/FormField";
import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";

const MIN_PASSWORD_LENGTH = 10;

/**
 * New password + confirmation form shared by activation (W-04) and reset (W-03).
 * Checks the SEC-7 rule in the browser for quick feedback; the server enforces it again.
 */
export function PasswordForm({ submitLabel, onSubmit, isSubmitting, serverError }) {
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [localError, setLocalError] = useState(null);

  const handleSubmit = (event) => {
    event.preventDefault();
    const isStrong =
      password.length >= MIN_PASSWORD_LENGTH && /[A-Za-z]/.test(password) && /\d/.test(password);
    if (!isStrong) return setLocalError("Use at least 10 characters with letters and digits.");
    if (password !== confirmation) return setLocalError("The two passwords do not match.");
    setLocalError(null);
    return onSubmit(password);
  };

  const error = localError || serverError;
  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      {error && <Alert tone="error">{error}</Alert>}
      <FormField id="password" label="New password" hint="At least 10 characters, with letters and digits.">
        <Input
          id="password"
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          required
        />
      </FormField>
      <FormField id="confirmation" label="Confirm password">
        <Input
          id="confirmation"
          type="password"
          autoComplete="new-password"
          value={confirmation}
          onChange={(event) => setConfirmation(event.target.value)}
          required
        />
      </FormField>
      <Button type="submit" className="w-full" disabled={isSubmitting}>
        {submitLabel}
      </Button>
    </form>
  );
}
