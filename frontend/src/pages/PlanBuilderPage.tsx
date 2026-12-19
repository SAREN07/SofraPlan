import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api, money } from '../services/api';
import type {
  ActivePlan,
  Diet,
  Preferences,
  PlanResult,
} from '../services/api';

let draft: Preferences = {
  budget: '1500',
  household_size: 2,
  dinner_count: 5,
  dietary_preference: 'none',
};
let draftInitialized = false;

export default function PlanBuilderPage() {
  const [preferences, setPreferences] = useState(draft);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  useEffect(() => {
  if (draftInitialized) return;

  const controller = new AbortController();

  api<{ plan: ActivePlan | null }>('/plan', {
    signal: controller.signal,
  })
    .then(data => {
      if (controller.signal.aborted || draftInitialized) return;

      if (data.plan) {
        draft = { ...data.plan.preferences };
        setPreferences(draft);
      }

      draftInitialized = true;
    })
    .catch(() => {
      // Keep the existing draft if the API is unavailable.
    });

  return () => controller.abort();
}, []);

  function update(values: Partial<Preferences>) {
  draftInitialized = true;
  draft = { ...preferences, ...values };
  setPreferences(draft);
}

  const servings = preferences.household_size * preferences.dinner_count;
  const allowance = Number(preferences.budget) / servings;

  async function generate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');

    if (!/^\d+(\.\d{1,2})?$/.test(preferences.budget) ||
        Number(preferences.budget) <= 0) {
      setError('Enter a positive budget with up to two decimal places.');
      return;
    }

    setBusy(true);
    try {
      const result = await api<PlanResult>('/plan/generate', {
  method: 'POST',
  body: JSON.stringify(preferences),
});

draft = { ...result.plan.preferences };
draftInitialized = true;
setPreferences(draft);

navigate('/meal-plan');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to generate plan.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="workspace">
      <p className="eyebrow">A week well planned.</p>
      <h1 className="mt-3 text-5xl md:text-6xl">Make room for good food.</h1>
      <p className="mt-4 text-secondary">
        Tell us about your household and your grocery budget.
      </p>

      <div className="mt-10 grid items-start gap-8 lg:grid-cols-[1.3fr_1fr]">
        <form className="panel space-y-6" onSubmit={generate}>
          <h2 className="text-3xl">Your preferences</h2>

          <label className="field-label">
            Grocery budget (TRY)
            <input className="input mt-2" type="number" min="0.01"
              step="0.01" max="999999999999.99" required
              value={preferences.budget}
              onChange={e => update({ budget: e.target.value })} />
          </label>

          <label className="field-label">
            Household size
            <select className="input mt-2"
              value={preferences.household_size}
              onChange={e => update({ household_size: Number(e.target.value) })}>
              {Array.from({ length: 10 }, (_, i) => i + 1).map(n =>
                <option key={n} value={n}>{n} {n === 1 ? 'person' : 'people'}</option>
              )}
            </select>
          </label>

          <label className="field-label">
            Number of dinners
            <select className="input mt-2"
              value={preferences.dinner_count}
              onChange={e => update({ dinner_count: Number(e.target.value) })}>
              {Array.from({ length: 7 }, (_, i) => i + 1).map(n =>
                <option key={n} value={n}>{n} dinners</option>
              )}
            </select>
          </label>

          <label className="field-label">
            Dietary preference
            <select className="input mt-2"
              value={preferences.dietary_preference}
              onChange={e => update({ dietary_preference: e.target.value as Diet })}>
              <option value="none">No restrictions</option>
              <option value="vegetarian">Vegetarian</option>
              <option value="vegan">Vegan</option>
            </select>
          </label>

          {error && <p className="rounded-md bg-danger-soft p-4 text-danger" role="alert">{error}</p>}

          <button className="action w-full" disabled={busy} type="submit" aria-busy={busy}>
            {busy && (
              <span aria-hidden="true" className="h-5 w-5 animate-spin rounded-full border-2 border-white/40 border-t-white" />
            )}
            {busy ? 'Planning your dinners...' : 'Generate my meal plan'}
          </button>
          {busy && (
            <p role="status" className="text-center text-sm text-secondary">
              Finding meals that fit your preferences, pantry and budget.
              Larger meal plans may take longer.
            </p>
          )}
        </form>

        <aside className="panel lg:sticky lg:top-24">
          <p className="eyebrow">Your week at a glance</p>
          <h2 className="mt-3 text-4xl">{money(Number(preferences.budget) || 0)}</h2>
          <p className="text-secondary">Total grocery budget</p>

          <dl className="my-6 divide-y divide-border">
            <div className="flex justify-between py-4">
              <dt>Household</dt><dd>{preferences.household_size} people</dd>
            </div>
            <div className="flex justify-between py-4">
              <dt>Dinners</dt><dd>{preferences.dinner_count}</dd>
            </div>
            <div className="flex justify-between py-4">
              <dt>Total servings</dt><dd>{servings}</dd>
            </div>
            <div className="flex justify-between py-4">
              <dt>Budget per serving</dt>
              <dd>{money(Number.isFinite(allowance) ? allowance : 0)}</dd>
            </div>
          </dl>

          <div className="rounded-lg bg-primary-soft p-5">
            <h3 className="text-xl">Shop your pantry first.</h3>
            <p className="my-3 text-sm">
              Add ingredients you already have before generating your plan.
            </p>
            <Link className="action-secondary" to="/pantry">Update my pantry</Link>
          </div>
          <p className="mt-4 text-sm text-secondary">
            The actual shopping estimate is calculated by the meal planner.
          </p>
        </aside>
      </div>
    </section>
  );
}
