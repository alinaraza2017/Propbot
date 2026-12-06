import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/cn";

/** Small labelled card of the W-06 summary row (client format, scope, closing date, requirements). */
export function SummaryCard({ label, value, className, children }) {
  return (
    <Card className={cn("p-5", className)}>
      <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">{label}</p>
      <p className="mt-2 text-xl font-bold">{value}</p>
      <div className="mt-1 text-sm text-muted-foreground">{children}</div>
    </Card>
  );
}
