import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export function PageHeader({
  title,
  description,
  crumbs,
  actions,
  kicker,
}: {
  title: string;
  description?: string;
  crumbs?: Array<{ label: string; to?: string }>;
  actions?: ReactNode;
  kicker?: string;
}) {
  return (
    <header className="mb-6">
      {crumbs && crumbs.length > 0 ? (
        <nav aria-label="Breadcrumb" className="mb-2 text-xs text-muted">
          {crumbs.map((crumb, index) => (
            <span key={`${crumb.label}-${index}`}>
              {index > 0 ? " / " : null}
              {crumb.to ? (
                <Link className="hover:text-ink" to={crumb.to}>
                  {crumb.label}
                </Link>
              ) : (
                crumb.label
              )}
            </span>
          ))}
        </nav>
      ) : null}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          {kicker ? <p className="font-script text-xl text-accent">{kicker}</p> : null}
          <h1 className="font-display text-3xl font-semibold tracking-tight text-ink">{title}</h1>
          {description ? <p className="mt-2 max-w-3xl text-sm leading-6 text-ink-soft">{description}</p> : null}
        </div>
        {actions}
      </div>
    </header>
  );
}
