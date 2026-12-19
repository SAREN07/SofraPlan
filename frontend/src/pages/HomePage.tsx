
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import RecipeImage from '../components/common/RecipeImage';
import { api, money } from '../services/api';
import type { ActivePlan, RecipeSummary } from '../services/api';

const featuredTitles = [
  'Mercimek Çorbası',
  'Nohut Yemeği',
  'Mercimek Köftesi',
];

const benefits = [
  {
    number: '01',
    title: 'Find inspiration',
    to: '/recipes',
    description:
      'Discover Turkish-inspired recipes for everyday cooking, with clear ingredients and estimated costs.',
  },
  {
    number: '02',
    title: 'Plan around your budget',
    to: '/plan-builder',
    description:
      'Choose your household size, dietary preferences and weekly budget. Let SofraPlan organize your dinners.',
  },
  {
    number: '03',
    title: 'Shop thoughtfully',
    to: '/grocery-list',
    description:
      'Make the most of ingredients you already own and shop only for what your meal plan needs.',
  },
];

export default function HomePage() {
  const [hasPlan, setHasPlan] = useState(false);
  const [featured, setFeatured] = useState<RecipeSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [recipeError, setRecipeError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };

    api<{ plan: ActivePlan | null }>('/plan', options)
      .then(data => {
        if (!controller.signal.aborted) {
          setHasPlan(Boolean(data.plan));
        }
      })
      .catch(() => {
        // Planning remains accessible if the API is unavailable.
      });

    api<{ items: RecipeSummary[] }>('/recipes', options)
      .then(data => {
        if (controller.signal.aborted) return;

        const selected = featuredTitles
          .map(title => data.items.find(recipe => recipe.title === title))
          .filter((recipe): recipe is RecipeSummary => Boolean(recipe));

        const remaining = data.items.filter(
          recipe => !selected.some(item => item.id === recipe.id),
        );

        setFeatured([...selected, ...remaining].slice(0, 3));
      })
      .catch(() => {
        if (!controller.signal.aborted) setRecipeError(true);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, []);

  const planRoute = hasPlan ? '/meal-plan' : '/plan-builder';

  return (
    <section className="workspace">
      {/* Editorial hero */}
      <div className="grid items-center gap-10 md:grid-cols-2">
        <div>
          <p className="eyebrow">
            A little planning. A lot of flavour.
          </p>

          <h1 className="mt-5 font-display text-5xl leading-[1.05] text-primary sm:text-6xl lg:text-7xl">
            Full plates,
            <br />
            <span className="italic text-accent">
              fuller wallets.
            </span>
          </h1>

          <p className="mt-6 max-w-md text-lg leading-relaxed text-secondary">
            Bring Turkish-inspired dinners to your table,
            make the most of your pantry and plan around
            your grocery budget.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-5">
            <Link className="action" to={planRoute}>
              {hasPlan ? 'Continue my plan' : 'Plan my week'}
            </Link>

            <Link
              className="font-semibold text-primary underline"
              to="/recipes"
            >
              Explore recipes
            </Link>
          </div>

          <p className="mt-6 text-sm text-secondary">
            Real recipes. Thoughtful planning. Less waste.
          </p>
        </div>

        <div className="overflow-hidden rounded-[2rem] bg-primary text-white">
          <RecipeImage
            title="Mercimek Çorbası"
            className="aspect-[4/3]"
          />

          <div className="px-6 py-7 text-center">
            <p className="font-display text-2xl italic">
              Sofran dolsun, cebin boşalmasın.
            </p>

            <p className="mt-2 text-sm text-white/80">
              Inspired by the Turkish table.
            </p>
          </div>
        </div>
      </div>

      {/* Product benefits */}
      <div className="mt-20">
        <p className="eyebrow">From pantry to plate</p>

        <h2 className="mt-3 text-4xl text-primary">
          Good food starts with a plan.
        </h2>

        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {benefits.map(benefit => (
            <Link
              key={benefit.number}
              to={benefit.to}
              className="panel transition hover:border-primary"
            >
              <span className="eyebrow">{benefit.number}</span>

              <h3 className="mt-3 text-2xl text-primary">
                {benefit.title}
              </h3>

              <p className="mt-3 leading-relaxed text-secondary">
                {benefit.description}
              </p>

              <p className="mt-5 font-semibold text-accent">
                Explore &rarr;
              </p>
            </Link>
          ))}
        </div>
      </div>

      {/* Featured recipes from the real catalogue */}
      <div className="mt-20">
        <div className="flex flex-wrap items-end justify-between gap-5">
          <div>
            <p className="eyebrow">A taste of SofraPlan</p>

            <h2 className="mt-3 text-4xl text-primary">
              Everyday favourites.
            </h2>

            <p className="mt-3 text-secondary">
              Discover comforting meals for your weekly table.
            </p>
          </div>

          <Link
            to="/recipes"
            className="font-semibold text-primary underline"
          >
            View all recipes &rarr;
          </Link>
        </div>

        {loading && (
          <p className="mt-8 text-secondary" role="status">
            Loading featured recipes...
          </p>
        )}

        {recipeError && (
          <p className="mt-8 text-secondary" role="status">
            Featured recipes are temporarily unavailable.
            You can still visit the recipe catalogue.
          </p>
        )}

        {!loading && !recipeError && featured.length === 0 && (
          <p className="mt-8 text-secondary">
            No recipes are available yet.
          </p>
        )}

        <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {featured.map(recipe => (
            <Link
              key={recipe.id}
              to={`/recipes/${recipe.id}`}
              className="panel transition hover:border-primary"
            >
              <RecipeImage
                title={recipe.title}
                className="mb-5 aspect-video"
              />

              <p className="eyebrow">
                {recipe.servings} servings
              </p>

              <h3 className="mt-2 text-2xl text-primary">
                {recipe.title}
              </h3>

              <p className="mt-4 font-semibold">
                {money(recipe.estimated_cost)}
              </p>

              <p className="mt-3 text-accent">
                View recipe &rarr;
              </p>
            </Link>
          ))}
        </div>

        <p className="mt-5 text-sm text-secondary">
          Illustrative prices in TRY, before pantry deductions.
        </p>
      </div>

      {/* Closing call to action */}
      <div className="mt-20 rounded-[2rem] bg-primary px-6 py-12 text-center text-white md:px-12">
        <h2 className="font-display text-4xl text-white">
          Your next good meal starts here.
        </h2>

        <p className="mx-auto mt-4 max-w-lg text-white/90">
          Plan your dinners, use what you have and make
          your grocery budget go further.
        </p>

        <Link
          to={planRoute}
          className="mt-7 inline-flex rounded-lg bg-white px-6 py-3 font-semibold text-primary transition hover:opacity-90"
        >
          {hasPlan ? 'Continue my plan' : 'Plan my week'}
        </Link>
      </div>

      <footer className="mt-16 flex flex-wrap justify-between gap-4 border-t border-primary/20 py-6 text-sm text-secondary">
        <p>SofraPlan — Full plates, fuller wallets.</p>

        <div className="flex flex-wrap gap-5">
          <span>CMP309 Web Programming</span>

          <a
            href={`${import.meta.env.BASE_URL}recipes/credits.html`}
            target="_blank"
            rel="noopener noreferrer"
            className="underline"
          >
            Photograph credits
          </a>
        </div>
      </footer>
    </section>
  );
}
