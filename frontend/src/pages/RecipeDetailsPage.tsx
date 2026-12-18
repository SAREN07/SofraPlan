import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api, money } from '../services/api';
import type { RecipeDetail } from '../services/api';

export default function RecipeDetailsPage() {
  const { id } = useParams();
  const [recipe, setRecipe] = useState<RecipeDetail | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;

    api<RecipeDetail>(`/recipes/${id}`)
      .then(data => { if (active) setRecipe(data); })
      .catch(e => { if (active) setError(e.message); });

    return () => { active = false; };
  }, [id]);

  return (
    <section className="workspace">
      <Link className="action-quiet" to="/recipes">
        &larr; All recipes
      </Link>

      {error && (
        <div className="panel mt-6 text-danger" role="alert">
          {error}
          <button className="action-secondary mt-4 block"
            onClick={() => window.location.reload()}>
            Try again
          </button>
        </div>
      )}

      {!recipe && !error && (
        <p className="mt-8" role="status">Loading recipe...</p>
      )}

      {recipe && (
        <>
          <div className="my-8 grid items-center gap-8 md:grid-cols-2">
            <div className="flex aspect-video items-center justify-center rounded-lg bg-primary">
              <div aria-hidden="true" className="flex h-48 w-48 items-center justify-center rounded-full border-[16px] border-brand-sand bg-brand-cream">
                <div className="h-28 w-28 rounded-full border-8 border-accent bg-brand-olive" />
              </div>
            </div>

            <div>
              <p className="eyebrow">From our kitchen to yours.</p>
              <h1 className="mt-3 text-5xl">{recipe.title}</h1>
              <p className="mt-4 text-secondary">
                {recipe.servings} servings
              </p>

              <div className="mt-4 flex flex-wrap gap-2">
                {recipe.eligible_diets.filter(d => d !== 'none').map(d => (
                  <span key={d} className="rounded-full bg-primary-soft px-3 py-1 text-sm capitalize text-primary">
                    {d}
                  </span>
                ))}
              </div>

              <p className="mt-4 text-3xl font-semibold text-primary">
                {money(recipe.estimated_cost)}
              </p>
              <p className="text-sm text-secondary">
                Estimated ingredient cost before pantry deductions
              </p>

              <Link className="action mt-6" to="/plan-builder">
                Plan my week
              </Link>
            </div>
          </div>

          <div className="grid items-start gap-6 md:grid-cols-2">
            <div className="panel">
              <h2 className="text-3xl">Ingredients</h2>
              <ul className="mt-4 divide-y divide-border">
                {recipe.ingredients.map(item => (
                  <li key={item.ingredient.id}
                    className="flex justify-between gap-4 py-3">
                    <span>{item.ingredient.name}</span>
                    <span className="text-secondary">
                      {Number(item.quantity)} {item.ingredient.unit}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="panel">
              <h2 className="text-3xl">Preparation</h2>
              <p className="mt-5 whitespace-pre-line leading-relaxed">
                {recipe.instructions}
              </p>
            </div>
          </div>

          <p className="mt-8 text-sm text-secondary">
            Prices are illustrative estimates in TRY.
          </p>
        </>
      )}
    </section>
  );
}
