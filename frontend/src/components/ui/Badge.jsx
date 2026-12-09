import { cn } from "@/lib/cn";

const TONES = Object.freeze({
  gray: "bg-gray-100 text-gray-600",
  violet: "bg-violet-100 text-violet-800",
  blue: "bg-blue-100 text-blue-800",
  amber: "bg-amber-100 text-amber-700",
  green: "bg-green-100 text-green-700",
  red: "bg-red-100 text-red-700",
  rose: "bg-rose-100 text-rose-700",
});

/** Small upper-case status pill (roles, statuses, ratings). */
export function Badge({ tone = "gray", className, ...props }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded px-2 py-0.5 text-xs font-bold uppercase tracking-wide",
        TONES[tone],
        className,
      )}
      {...props}
    />
  );
}
