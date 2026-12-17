import type { ReactNode } from 'react';

type TagTone = 'primary' | 'accent' | 'neutral';

const toneClass: Record<TagTone, string> = {
  primary: 'bg-primary-soft text-primary',
  accent: 'bg-accent-soft text-accent-hover',
  neutral: 'bg-surface-sunken text-text-main',
};

interface TagProps {
  children: ReactNode;
  tone?: TagTone;
}

/** Small functional label, e.g. a dietary tag. Use sparingly, not as decoration. */
export default function Tag({ children, tone = 'primary' }: TagProps) {
  return (
    <span
      className={`inline-flex items-center rounded-sm px-2 py-0.5 text-sm font-medium ${toneClass[tone]}`}
    >
      {children}
    </span>
  );
}
