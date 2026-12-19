import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, money } from '../services/api';
import type { GroceryResult } from '../services/api';

export default function GroceryListPage() {
  const [grocery, setGrocery] = useState<GroceryResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [checked, setChecked] = useState<number[]>([]);

  useEffect(() => {
    let active = true;
    api<{ grocery_list: GroceryResult | null }>('/grocery-list')
      .then(data => { if (active) setGrocery(data.grocery_list); })
      .catch(e => { if (active) setError(e.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, []);

  const purchases = grocery?.items.filter(i => Number(i.purchase_quantity) > 0) ?? [];
  const purchasedCount = purchases.filter(i => checked.includes(i.ingredient_id)).length;
  const remainingCount = purchases.length - purchasedCount;
  const progress = purchases.length === 0
    ? 100
    : (purchasedCount / purchases.length) * 100;
  const pantryCoveredCount = grocery?.items.filter(
    i => Number(i.covered_quantity) > 0
  ).length ?? 0;

  return (
    <section className="workspace">
      <p className="eyebrow">Shop smarter, cook happier.</p>
      <h1 className="mt-3 text-5xl md:text-6xl">Your shopping list.</h1>
      <p className="mt-4 text-secondary">
        Everything you need, minus what you already have.
      </p>

      {loading && <p className="mt-8" role="status">Preparing your grocery list...</p>}

      {error && <div className="panel mt-8 text-danger" role="alert">
        {error}
        <button className="action-secondary mt-4 block"
          onClick={() => window.location.reload()}>Try again</button>
      </div>}

      {!loading && !error && !grocery && (
        <div className="panel mt-8">
          <h2 className="text-3xl">Let's plan dinner first.</h2>
          <p className="my-4">Generate a meal plan to create your grocery list.</p>
          <Link className="action" to="/plan-builder">Create a plan</Link>
        </div>
      )}

      {grocery && (
        <div className="mt-10 grid items-start gap-8 lg:grid-cols-[1.7fr_1fr]">
          <div className="panel order-2 lg:order-1">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-3xl">Ingredients</h2>
              <span className="text-sm text-secondary">
                {purchasedCount} of {purchases.length} purchased
              </span>
            </div>

            <div className="mt-4">
              <div
                className="h-2 overflow-hidden rounded-full bg-primary-soft"
                role="progressbar"
                aria-label="Shopping progress"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={Math.round(progress)}
              >
                <div
                  className="h-full rounded-full bg-primary transition-all duration-300 motion-reduce:transition-none"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="mt-2 text-sm text-secondary" aria-live="polite">
                {remainingCount === 0
                  ? 'Everything is covered or purchased.'
                  : `${remainingCount} ${remainingCount === 1 ? 'item' : 'items'} left to buy`}
              </p>
            </div>

            {purchases.length === 0 && (
              <p className="mt-5 rounded-lg bg-primary-soft p-4">
                Your pantry covers all the ingredients in this plan.
              </p>
            )}

            <div className="mt-6 divide-y divide-border">
              {grocery.items.map(item => {
                const covered = Number(item.purchase_quantity) === 0;
                const done = checked.includes(item.ingredient_id);

                return (
                  <div key={item.ingredient_id} className="flex items-start gap-4 py-5">
                    <input type="checkbox"
                      className="mt-2 h-5 w-5 accent-primary"
                      aria-label={`Mark ${item.name} purchased`}
                      disabled={covered}
                      checked={covered || done}
                      onChange={e => setChecked(old =>
                        e.target.checked
                          ? [...old, item.ingredient_id]
                          : old.filter(id => id !== item.ingredient_id)
                      )} />
                    <div className="min-w-0 flex-1">
                      <p className={`font-semibold ${done ? 'line-through text-secondary' : ''}`}>
                        {item.name}
                      </p>
                      <p className="mt-1 text-sm text-secondary">
                        Needed: {Number(item.required_quantity)} {item.unit}
                      </p>
                      <p className="text-sm text-secondary">
                        Pantry covers: {Number(item.covered_quantity)} {item.unit}
                      </p>
                      <p className="mt-2 font-medium text-primary">
                        {covered ? 'Already covered' : `Buy ${Number(item.purchase_quantity)} ${item.unit}`}
                      </p>
                    </div>
                    <span className="font-semibold">{money(item.estimated_cost)}</span>
                  </div>
                );
              })}
            </div>
          </div>

          <aside className="panel order-1 lg:order-2 lg:sticky lg:top-24">
            <p className="eyebrow">Your estimated receipt</p>
            <h2 className="mt-4 text-4xl">{money(grocery.summary.estimated_total)}</h2>
            <p className="text-secondary">Total shopping cost</p>

            <div className="mt-5 rounded-lg bg-primary-soft p-4">
              <p className="font-semibold text-primary">
                {pantryCoveredCount > 0
                  ? 'Your pantry is helping.'
                  : 'Make the most of your pantry.'}
              </p>
              <p className="mt-1 text-sm text-secondary">
                {pantryCoveredCount > 0
                  ? `${pantryCoveredCount} of ${grocery.items.length} ingredients covered fully or partially by your pantry.`
                  : 'No ingredients are currently covered. Add what you already have to reduce shopping costs.'}
              </p>
            </div>
            <dl className="my-6 divide-y divide-border">
              <div className="flex justify-between py-3">
                <dt>Budget</dt><dd>{money(grocery.summary.budget)}</dd>
              </div>
              <div className="flex justify-between py-3">
                <dt>Remaining</dt>
                <dd className={grocery.summary.over_budget ? 'text-danger' : 'text-primary'}>
                  {money(grocery.summary.remaining_budget)}
                </dd>
              </div>
              <div className="flex justify-between py-3">
                <dt>Items to buy</dt><dd>{purchases.length}</dd>
              </div>
            </dl>
            <p className="text-sm text-secondary">
              Prices are illustrative estimates in TRY, not live supermarket prices.
              Shopping checkmarks do not change your pantry stock.
            </p>
            <div className="mt-6 grid gap-3">
              <button className="action" onClick={() => window.print()}>Print shopping list</button>
              <Link className="action-secondary" to="/meal-plan">Back to meal plan</Link>
              <Link className="action-quiet" to="/pantry">Update pantry</Link>
            </div>
          </aside>
        </div>
      )}
    </section>
  );
}
