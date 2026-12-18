import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import RecipeImage from '../components/common/RecipeImage';
import { api, money } from '../services/api';
import type { RecipeSummary } from '../services/api';

export default function RecipeCataloguePage() {
  const [recipes, setRecipes] = useState<RecipeSummary[]>([]);
  const [search, setSearch] = useState('');
  const [diet, setDiet] = useState('none');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api<{ items: RecipeSummary[] }>('/recipes')
      .then(data => setRecipes(data.items))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const filtered = recipes.filter(r =>
    r.title.toLowerCase().includes(search.toLowerCase()) &&
    (diet === 'none' || r.eligible_diets.some(d => d === diet))
  );

  return (
    <section className="workspace">
      <p className="eyebrow">Good food, everyday.</p>
      <h1 className="mt-3 text-5xl">Find your next favourite.</h1>
      <p className="mt-4 text-secondary">
        Discover affordable Turkish-inspired meals.
      </p>
      <div className="my-8 grid gap-4 sm:grid-cols-2">
        <label className="field-label">
          Search recipes
          <input className="input mt-2" value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Search recipes..." />
        </label>
        <label className="field-label">
          Dietary preference
          <select className="input mt-2" value={diet}
            onChange={e => setDiet(e.target.value)}>
            <option value="none">All recipes</option>
            <option value="vegetarian">Vegetarian</option>
            <option value="vegan">Vegan</option>
          </select>
        </label>
      </div>
      {loading && <p role="status">Loading recipes...</p>}
      {error && <div className="panel text-danger" role="alert">
        {error}
        <button className="action-secondary mt-4 block"
          onClick={() => window.location.reload()}>Try again</button>
      </div>}
      {!loading && !error && (
        <>
          <p className="mb-5 text-secondary">{filtered.length} recipes</p>
          {filtered.length === 0 && <p>No matching recipes.</p>}
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map(r => (
              <Link key={r.id} to={`/recipes/${r.id}`}
                className="panel transition hover:border-primary">
                <RecipeImage key={r.title} title={r.title} className="mb-5 aspect-video" />
                <p className="eyebrow">{r.servings} servings</p>
                <h2 className="mt-2 text-2xl">{r.title}</h2>
                <p className="mt-4 font-semibold">{money(r.estimated_cost)}</p>
                <p className="mt-3 text-accent">View recipe &rarr;</p>
              </Link>
            ))}
          </div>
        </>
      )}
      <p className="mt-8 text-sm text-secondary">
        Illustrative prices in TRY, before pantry deductions.
        {' '}
        <a
          href={`${import.meta.env.BASE_URL}recipes/credits.html`}
          className="underline text-primary"
          target="_blank"
          rel="noopener noreferrer"
        >
          Photograph credits
        </a>
      </p>
    </section>
  );
}
