import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import type { Ingredient, PantryItem } from '../services/api';

export default function PantryPage() {
  const [ingredients, setIngredients] = useState<Ingredient[]>([]);
  const [items, setItems] = useState<PantryItem[]>([]);
  const [selected, setSelected] = useState('');
  const [quantity, setQuantity] = useState('');
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  async function load() {
    setLoading(true);
    setError('');
    try {
      const [catalogue, pantry] = await Promise.all([
        api<{ items: Ingredient[] }>('/ingredients'),
        api<{ items: PantryItem[] }>('/pantry'),
      ]);
      setIngredients(catalogue.items);
      setItems(pantry.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to load pantry.');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { void Promise.resolve().then(load); }, []);

  const ingredient = ingredients.find(i => String(i.id) === selected);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!ingredient) return;
    setError('');
    setNotice('');

    if (!/^\d+(\.\d{1,3})?$/.test(quantity)) {
      setError('Enter a nonnegative quantity with up to three decimal places.');
      return;
    }

    setBusy(true);
    try {
      await api(`/pantry/${ingredient.id}`, {
        method: 'PUT',
        body: JSON.stringify({ quantity, unit: ingredient.unit }),
      });
      setSelected('');
      setQuantity('');
      await load();
      setNotice('Pantry update submitted.');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to save ingredient.');
    } finally {
      setBusy(false);
    }
  }

  async function remove(id: number) {
    setBusy(true);
    setError('');
    setNotice('');
    try {
      await api(`/pantry/${id}`, { method: 'DELETE' });
      await load();
      setNotice('Pantry removal submitted.');
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Unable to remove ingredient.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="workspace">
      <p className="eyebrow">Waste less. Enjoy more.</p>
      <h1 className="mt-3 text-5xl">What's in your pantry?</h1>
      <p className="mt-4 text-secondary">
        Make the most of ingredients you already have at home.
      </p>

      {error && <div className="panel mt-6 text-danger" role="alert">
        {error}
        <button className="action-secondary ml-4" onClick={load}>Refresh</button>
      </div>}
      {notice && <p className="mt-4 text-primary" role="status">{notice}</p>}

      <div className="mt-10 grid items-start gap-6 lg:grid-cols-[1fr_1.5fr]">
        <form className="panel space-y-5" onSubmit={save}>
          <h2 className="text-3xl">Add or update stock</h2>
          <label className="field-label">
            Ingredient
            <select className="input mt-2" required value={selected}
              onChange={e => setSelected(e.target.value)}>
              <option value="">Choose an ingredient</option>
              {ingredients.map(i =>
                <option key={i.id} value={i.id}>{i.name}</option>
              )}
            </select>
          </label>
          <label className="field-label">
            Available quantity {ingredient ? `(${ingredient.unit})` : ''}
            <input className="input mt-2" type="number" min="0"
              step="0.001" required value={quantity}
              onChange={e => setQuantity(e.target.value)} />
          </label>
          <p className="text-sm text-secondary">
            Enter the total amount you currently have. Zero removes the item.
          </p>
          <button className="action w-full" disabled={busy || loading || !ingredient}>
            {busy ? 'Saving...' : 'Save ingredient'}
          </button>
        </form>

        <div className="panel">
          <h2 className="text-3xl">Your ingredients</h2>
          {loading && <p className="mt-5" role="status">Loading pantry...</p>}
          {!loading && !error && items.length === 0 &&
            <p className="mt-5 text-secondary">Your pantry is empty. Add an ingredient to get started.</p>}
          {!loading && !error && (
            <ul className="mt-5 divide-y divide-border">
              {items.map(item => (
                <li key={item.ingredient.id} className="flex flex-wrap items-center justify-between gap-4 py-4">
                  <div>
                    <p className="font-semibold">{item.ingredient.name}</p>
                    <p className="text-secondary">
                      {Number(item.available_quantity)} {item.ingredient.unit}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <button className="action-secondary action-sm" disabled={busy}
                      onClick={() => {
                        setSelected(String(item.ingredient.id));
                        setQuantity(item.available_quantity);
                      }}>Edit</button>
                    <button className="action-quiet" disabled={busy}
                      onClick={() => remove(item.ingredient.id)}>Remove</button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          <Link className="action mt-6" to="/plan-builder">Continue planning</Link>
        </div>
      </div>
    </section>
  );
}


