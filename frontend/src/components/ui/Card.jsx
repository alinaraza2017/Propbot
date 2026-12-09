import { cn } from "@/lib/cn";

/** White rounded panel used for forms, tables and summaries. */
export function Card({ className, ...props }) {
  return (
    <div className={cn("rounded-xl border bg-card text-card-foreground shadow-sm", className)} {...props} />
  );
}
