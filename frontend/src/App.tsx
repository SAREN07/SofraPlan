
import { BrowserRouter, Routes, Route } from 'react-router-dom';

import Layout from './components/layout/Layout';

import HomePage from './pages/HomePage';
import RecipeCataloguePage from './pages/RecipeCataloguePage';
import RecipeDetailsPage from './pages/RecipeDetailsPage';
import PlanBuilderPage from './pages/PlanBuilderPage';
import PantryPage from './pages/PantryPage';
import WeeklyMealPlanPage from './pages/WeeklyMealPlanPage';
import GroceryListPage from './pages/GroceryListPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="/recipes" element={<RecipeCataloguePage />} />
          <Route path="/recipes/:id" element={<RecipeDetailsPage />} />
          <Route path="/plan-builder" element={<PlanBuilderPage />} />
          <Route path="/pantry" element={<PantryPage />} />
          <Route path="/meal-plan" element={<WeeklyMealPlanPage />} />
          <Route path="/grocery-list" element={<GroceryListPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
