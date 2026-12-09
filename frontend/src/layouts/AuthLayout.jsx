import { BrandMark } from "@/components/BrandMark";

/** Lavender full-page background with the PropBot brand above a centred card (W-01–W-04). */
export function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <main className="flex min-h-screen flex-col items-center bg-violet-50 px-4 py-16">
      <BrandMark className="mb-8 text-center" size="lg" />
      <section className="w-full max-w-md rounded-xl border bg-card p-8 shadow-sm">
        <h1 className="text-2xl font-extrabold">{title}</h1>
        {subtitle && <p className="mt-1 text-muted-foreground">{subtitle}</p>}
        <div className="mt-6">{children}</div>
      </section>
      {footer && <div className="mt-6 w-full max-w-md">{footer}</div>}
    </main>
  );
}
