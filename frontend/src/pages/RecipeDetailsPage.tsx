import { useParams } from 'react-router-dom';

export default function RecipeDetailsPage() {
  const { id } = useParams<{ id: string }>();

  return (
    <section className="p-6">
      <h1 className="text-2xl font-semibold">Recipe Details</h1>
      <p>Recipe ID: {id}</p>
      <p>Coming soon.</p>
    </section>
  );
}