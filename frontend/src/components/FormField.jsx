import { Label } from "@/components/ui/Label";

/**
 * Label, control and optional hint for one form field.
 * @param {{ id: string, label: string, hint?: string, children: React.ReactNode, className?: string }} props
 */
export function FormField({ id, label, hint, children, className }) {
  return (
    <div className={className}>
      <Label htmlFor={id}>{label}</Label>
      {children}
      {hint && <p className="mt-1.5 text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}
