import { cn } from "@/lib/cn";

/** "PropBot – Proposal Engine" word mark of the mockups. */
export function BrandMark({ className, size = "md" }) {
  return (
    <div className={className}>
      <p className={cn("font-extrabold text-brand", size === "lg" ? "text-4xl" : "text-2xl")}>PropBot</p>
      <p
        className={cn(
          "text-xs font-bold uppercase tracking-[0.2em] text-muted-foreground",
          size === "lg" && "mt-2",
        )}
      >
        Proposal Engine
      </p>
    </div>
  );
}
