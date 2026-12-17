interface PlateMarkProps {
  className?: string;
  /** "full" shows the olive dish; "empty" shows a bare plate for empty states. */
  variant?: 'full' | 'empty';
}

/** The SofraPlan plate motif. Decorative, so hidden from screen readers. */
export default function PlateMark({ className, variant = 'full' }: PlateMarkProps) {
  const empty = variant === 'empty';
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      viewBox="0 0 48 48"
      fill="none"
      className={className}
    >
      <circle cx="24" cy="24" r="22" fill="#f2e2bf" stroke="#d9b77e" strokeWidth="3" />
      <circle
        cx="24"
        cy="24"
        r="13"
        fill={empty ? '#faf6ed' : '#76874d'}
        stroke={empty ? '#d9b77e' : '#a64b32'}
        strokeWidth={empty ? 1.5 : 3}
      />
      {!empty && <circle cx="24" cy="24" r="7" stroke="#f2e2bf" strokeWidth="1.5" />}
    </svg>
  );
}
