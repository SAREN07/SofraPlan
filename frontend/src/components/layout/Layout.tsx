
import { NavLink, Outlet, useLocation } from 'react-router-dom';

const navigation = [
  { label: 'Home', to: '/' },
  { label: 'Recipes', to: '/recipes' },
  { label: 'Plan', to: '/plan-builder' },
  { label: 'Pantry', to: '/pantry' },
  { label: 'Grocery List', to: '/grocery-list' },
];

export default function Layout() {
  const { pathname } = useLocation();

  return (
    <div className="min-h-screen bg-surface text-text-main">
      <header className="border-b border-secondary/20">
        <nav
          aria-label="Main navigation"
          className="mx-auto flex max-w-7xl flex-wrap items-center
                     justify-between gap-4 px-6 py-4"
        >
          <NavLink
            to="/"
            className="text-xl font-bold text-primary"
          >
            SofraPlan
          </NavLink>

          <div className="flex flex-wrap items-center gap-6">
            {navigation.map(({ label, to }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `text-sm font-medium transition-colors ${
                    isActive ||
                    (to === '/plan-builder' && pathname === '/meal-plan')
                      ? 'text-primary'
                      : 'text-text-main hover:text-primary'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </div>
        </nav>
      </header>

      <main>
        <Outlet />
      </main>
    </div>
  );
}
