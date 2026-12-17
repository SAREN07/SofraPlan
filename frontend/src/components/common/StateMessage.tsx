import type { ReactNode } from 'react';

import { Button } from './Button';
import PlateMark from './PlateMark';

/** Shown while data loads. Announced politely to screen readers. */
export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <div role="status" className="flex items-center gap-4 py-16 text-secondary">
      <PlateMark className="size-10 animate-spin [animation-duration:2.4s]" />
      <span>{label}</span>
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  description?: ReactNode;
  /** The next step, usually a Button or ButtonLink. */
  action?: ReactNode;
}

/** Nothing to show yet: say why and offer the next step. */
export function EmptyState({ title, description, action }: EmptyStateProps) {
  return (
    <div className="panel flex flex-col items-center px-6 py-14 text-center">
      <PlateMark variant="empty" className="size-20" />
      <h2 className="mt-6 text-2xl">{title}</h2>
      {description && <div className="mt-3 max-w-md text-secondary">{description}</div>}
      {action && <div className="mt-8">{action}</div>}
    </div>
  );
}

interface ErrorStateProps {
  title?: string;
  /** What went wrong and how to fix it. */
  message: ReactNode;
  onRetry?: () => void;
}

/** Something failed: explain it plainly and offer a retry when possible. */
export function ErrorState({
  title = 'This couldn’t be loaded',
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="rounded-[var(--radius-panel)] border border-pomegranate/30 bg-pomegranate-soft p-6"
    >
      <h2 className="font-sans text-lg font-semibold text-pomegranate">{title}</h2>
      <div className="mt-2 text-ink">{message}</div>
      {onRetry && (
        <Button variant="secondary" size="sm" className="mt-5" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
