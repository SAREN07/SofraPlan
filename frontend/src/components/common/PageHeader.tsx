import type { ReactNode } from 'react';

interface PageHeaderProps {
  title: string;
  /** Short italic lead-in above the title. Use only when it adds context. */
  eyebrow?: string;
  description?: ReactNode;
  /** Buttons or links shown beside the title on wide screens. */
  actions?: ReactNode;
}

export default function PageHeader({ title, eyebrow, description, actions }: PageHeaderProps) {
  return (
    <header className="mb-10 flex flex-col gap-6 md:mb-14 md:flex-row md:items-end md:justify-between">
      <div className="max-w-2xl">
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1 className="mt-2 text-4xl md:text-5xl">{title}</h1>
        {description && (
          <div className="mt-4 text-lg leading-relaxed text-secondary">{description}</div>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-3">{actions}</div>}
    </header>
  );
}
