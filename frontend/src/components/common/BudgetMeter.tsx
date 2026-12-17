import { formatTRY } from '../../lib/format';

interface BudgetMeterProps {
  /** BudgetSummary.budget from the API, e.g. "1500.00". */
  budget: string;
  /** BudgetSummary.estimated_total, e.g. "1180.00". */
  estimatedTotal: string;
  /** BudgetSummary.remaining_budget; negative when over budget, e.g. "-225.50". */
  remainingBudget: string;
  /** BudgetSummary.over_budget, decided by the backend. */
  overBudget: boolean;
  label?: string;
}

/**
 * Displays a backend BudgetSummary. It does not calculate costs or decide
 * whether the plan is over budget; it only shows the values it is given.
 * The bar width is a visual approximation of total ÷ budget.
 */
export default function BudgetMeter({
  budget,
  estimatedTotal,
  remainingBudget,
  overBudget,
  label = 'Estimated total',
}: BudgetMeterProps) {
  const budgetValue = Number(budget);
  const totalValue = Number(estimatedTotal);
  const fill =
    budgetValue > 0 && Number.isFinite(totalValue)
      ? Math.min(Math.max(totalValue / budgetValue, 0), 1) * 100
      : 100;
  const difference = remainingBudget.replace(/^-/, '');

  return (
    <div className="panel panel-tinted">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <span className="font-medium text-secondary">{label}</span>
        <span className="tabular-nums text-secondary">
          Budget <span className="font-semibold text-ink">{formatTRY(budget)}</span>
        </span>
      </div>

      <p className="mt-1 font-display text-4xl font-medium tabular-nums text-primary">
        {formatTRY(estimatedTotal)}
      </p>

      <div
        role="meter"
        aria-label={`${label} compared with budget`}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(fill)}
        aria-valuetext={`${formatTRY(estimatedTotal)} of ${formatTRY(budget)}`}
        className="mt-5 h-3 overflow-hidden rounded-full bg-paper-raised ring-1 ring-sand ring-inset"
      >
        <div
          className={`h-full rounded-full ${overBudget ? 'bg-pomegranate' : 'bg-olive'}`}
          style={{ width: `${fill}%` }}
        />
      </div>

      <p
        className={`mt-3 text-sm font-semibold ${overBudget ? 'text-pomegranate' : 'text-olive-text'}`}
      >
        {overBudget
          ? `${formatTRY(difference)} over budget`
          : `${formatTRY(difference)} left in budget`}
      </p>
    </div>
  );
}
