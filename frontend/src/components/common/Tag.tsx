import type { ReactNode } from 'react';

type TagTone = 'olive' | 'terracotta' | 'neutral';

const toneClass: Record<TagTone, string> = {
  olive: 'bg-olive-soft text-olive-deep',
  terracotta: 'bg-terracotta-soft text-terracotta-deep',
  neutral: 'bg-cream text-ink',
};

interface TagProps {
  children: ReactNode;
  tone?: TagTone;
}

/** Small label for dietary tags, statuses and similar short metadata. */
export default function Tag({ children, tone = 'olive' }: TagProps) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-3 py-1 text-sm font-medium ${toneClass[tone]}`}
    >
      {children}
    </span>
  );
}
