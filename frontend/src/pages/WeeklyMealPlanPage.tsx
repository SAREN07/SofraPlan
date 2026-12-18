import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import RecipeImage from '../components/common/RecipeImage';
import { api, money } from '../services/api';
import type { ActivePlan, PlanResult } from '../services/api';

export default function WeeklyMealPlanPage() {
  const [plan, setPlan] = useState<ActivePlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    let active = true;
    api<{ plan: ActivePlan | null }>('/plan')
      .then(data => { if (active) setPlan(data.plan); })
      .catch(e => { if (active) setError(e.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  async function swap(day: number, recipeId: number) {
    setBusy(day);
    setError('');
    setNotice('');
    try {
      const result = await api<PlanResult>(`/plan/meals/${day}/swap`, {
        method: 'POST',
        body: JSON.stringify({ expected_recipe_id: recipeId }),
      });
      setPlan(result.plan);
      setNotice(`Dinner ${day} has been replaced.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to replace dinner.');
      try {
        const current = await api<{ plan: ActivePlan | null }>('/plan');
        setPlan(current.plan);
      } catch {
        setPlan(null);
      }
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="workspace">
      <p className="eyebrow">Dinner is taken care of.</p>
      <h1 className="mt-3 text-5xl md:text-6xl">Your weekly table.</h1>
      <p className="mt-4 text-secondary">
        Thoughtfully planned meals for your household and budget.
      </p>

      {loading && <p className="mt-8" role="status">Loading your meal plan...</p>}

      {error && <div className="panel mt-6 text-danger" role="alert">
        {error}
        <button className="action-secondary mt-3 block"
          onClick={() => window.location.reload()}>Refresh plan</button>
      </div>}

      {notice && <p className="mt-4 text-primary" role="status">{notice}</p>}

      {!loading && !plan && !error && (
        <div className="panel mt-8">
          <h2 className="text-3xl">Your table is waiting.</h2>
          <p className="my-4 text-secondary">Create a meal plan to see your dinners here.</p>
          <Link className="action" to="/plan-builder">Plan my week</Link>
        </div>
      )}

      {plan && (
        <div className="mt-10 grid items-start gap-8 lg:grid-cols-[1.6fr_1fr]">
          <div className="space-y-4">
            {plan.meals.map(meal => (
              <article key={meal.day} className="panel flex flex-wrap items-center gap-5">
                <RecipeImage key={meal.title} title={meal.title} className="h-24 w-24 shrink-0" />
                <div className="min-w-0 flex-1">
                  <p className="eyebrow">Dinner {meal.day}</p>
                  <h2 className="mt-2 text-2xl">{meal.title}</h2>
                  <p className="mt-2 text-secondary">{meal.servings} servings</p>
                  <Link className="action-quiet" to={`/recipes/${meal.recipe_id}`}>
                    View recipe
                  </Link>
                </div>
                <button className="action-secondary action-sm"
                  disabled={busy !== null}
                  onClick={() => swap(meal.day, meal.recipe_id)}>
                  {busy === meal.day ? 'Replacing...' : 'Swap meal'}
                </button>
              </article>
            ))}
          </div>

          <aside className="panel lg:sticky lg:top-24">
            <p className="eyebrow">Your budget</p>
            <h2 className="mt-3 text-4xl">{money(plan.summary.estimated_total)}</h2>
            <p className="text-secondary">Estimated shopping total</p>

            <div className="mt-6 flex justify-between text-sm text-secondary">
              <span>Budget used</span>
              <span>{(Number(plan.summary.estimated_total) / Number(plan.summary.budget) * 100).toFixed(1)}%</span>
            </div>
            <div
              role="meter"
              aria-label="Budget used"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.min(100, Number(plan.summary.estimated_total) / Number(plan.summary.budget) * 100)}
              aria-valuetext={`${money(plan.summary.estimated_total)} of ${money(plan.summary.budget)}`}
              className="mt-2 h-3 overflow-hidden rounded-full bg-surface-sunken"
            >
              <div
                className={`h-full rounded-full transition-all duration-500 ${plan.summary.over_budget ? 'bg-danger' : 'bg-primary'}`}
                style={{ width: `${Math.min(100, Number(plan.summary.estimated_total) / Number(plan.summary.budget) * 100)}%` }}
              />
            </div>

            <dl className="my-5 divide-y divide-border">
              <div className="flex justify-between py-3">
                <dt>Total budget</dt><dd>{money(plan.summary.budget)}</dd>
              </div>
              <div className="flex justify-between py-3">
                <dt>Remaining</dt>
                <dd className={plan.summary.over_budget ? 'text-danger' : 'text-primary'}>
                  {money(plan.summary.remaining_budget)}
                </dd>
              </div>
            </dl>

            <p className={`rounded-md p-3 ${plan.summary.over_budget ? 'bg-danger-soft text-danger' : 'bg-primary-soft text-primary'}`}>
              {plan.summary.over_budget ? 'Your plan is over budget.' : 'Your plan is within budget.'}
            </p>

            <div className="mt-6 grid gap-3">
              <Link className="action" to="/grocery-list">View grocery list</Link>
              <Link className="action-secondary" to="/pantry">Update pantry</Link>
              <Link className="action-quiet" to="/plan-builder">Change preferences</Link>
            </div>

            <p className="mt-4 text-sm text-secondary">
              Illustrative prices, adjusted for your pantry stock.
            </p>
          </aside>
        </div>
      )}
    </section>
  );
}
