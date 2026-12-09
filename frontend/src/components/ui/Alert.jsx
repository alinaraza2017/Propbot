import { AlertTriangle, CheckCircle2, Info, XCircle } from "lucide-react";

import { cn } from "@/lib/cn";

const TONES = Object.freeze({
  error: { style: "border-red-200 bg-red-50 text-red-800", Icon: XCircle },
  warning: { style: "border-amber-200 bg-amber-50 text-amber-800", Icon: AlertTriangle },
  success: { style: "border-green-200 bg-green-50 text-green-800", Icon: CheckCircle2 },
  info: { style: "border-blue-100 bg-blue-50 text-blue-900", Icon: Info },
});

/**
 * Message banner with the colour convention of Section 2.8.1:
 * red = blocking error, amber = warning, green = confirmation, blue = information.
 * `icon` replaces the tone's default icon.
 */
export function Alert({ tone = "info", icon, className, children, action }) {
  const { style } = TONES[tone];
  const Icon = icon ?? TONES[tone].Icon;
  return (
    <div
      role={tone === "error" ? "alert" : "status"}
      className={cn("flex gap-3 rounded-lg border p-4 text-sm", style, className)}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="flex-1">{children}</div>
      {action}
    </div>
  );
}
