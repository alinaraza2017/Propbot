/**
 * Breadcrumb, title, subtitle and action buttons at the top of every screen (USE-1).
 * @param {{ breadcrumb: string[], title: string, subtitle?: string, actions?: React.ReactNode }} props
 */
export function PageHeader({ breadcrumb, title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div>
        <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
          {breadcrumb.join(" › ")}
        </p>
        <h1 className="mt-1 text-3xl font-extrabold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-muted-foreground">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}
