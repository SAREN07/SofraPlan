import { formatTRY } from '../../lib/format';

interface PriceProps {
  /** Decimal string from the API (e.g. "18.00") or a number. */
  amount: string | number;
  /** Larger serif figure for totals. */
  emphasis?: boolean;
  className?: string;
}

/** An estimated amount in Turkish lira. */
export function Price({ amount, emphasis = false, className }: PriceProps) {
  const style = emphasis
    ? 'font-display text-3xl font-medium text-primary'
    : 'font-semibold text-text-main';
  return (
    <span className={[style, 'tabular-nums', className].filter(Boolean).join(' ')}>
      {formatTRY(amount)}
    </span>
  );
}

/**
 * Required disclaimer wherever prices appear: SofraPlan uses
 * illustrative estimates, not live store prices.
 */
export function EstimateNote({ className }: { className?: string }) {
  return (
    <p className={['text-sm text-secondary', className].filter(Boolean).join(' ')}>
      Prices are illustrative estimates, not live store prices.
    </p>
  );
}
