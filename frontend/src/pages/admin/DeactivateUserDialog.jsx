import { Alert } from "@/components/ui/Alert";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { useAuth } from "@/hooks/useAuth";
import { useSubmit } from "@/hooks/useSubmit";

/**
 * W-38 Deactivate User Confirmation: deactivation takes effect on the user's next request.
 * Implements FR-13.5.
 */
export function DeactivateUserDialog({ user, onOpenChange, onDeactivated }) {
  const { api } = useAuth();
  const { submit, isSubmitting, error } = useSubmit((userId) => api.users.deactivate(userId));

  const handleConfirm = async () => {
    const result = await submit(user.user_id);
    if (result) {
      onDeactivated(result);
      onOpenChange(false);
    }
  };

  return (
    <Dialog open={Boolean(user)} onOpenChange={onOpenChange} title="Deactivate user?">
      {user && (
        <div className="space-y-4">
          {error && <Alert tone="error">{error}</Alert>}
          <p className="text-sm">
            <strong>{user.name}</strong> ({user.email}) will be signed out immediately and can no longer sign
            in.
          </p>
          <Alert tone="warning">
            Deactivating sets is_active = false and increments the token version, so every token issued to
            this user is rejected on its next use.
          </Alert>
          <div className="flex justify-end gap-3">
            <Button variant="outline" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleConfirm} disabled={isSubmitting}>
              Deactivate
            </Button>
          </div>
        </div>
      )}
    </Dialog>
  );
}
