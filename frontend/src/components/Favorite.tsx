import { useState } from 'react';
import type { Recipe } from '../types';
import api from '../lib/api';

export default function Favorite({ recipe, onSave }: {
  recipe: Recipe; onSave: (updated: Recipe) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  async function save() {
    setBusy(true);
    setError(false);
    try {
      const updated = await api.put<Recipe>('/api/recipes/' + recipe.id, { is_favorite: !recipe.is_favorite });
      onSave(updated);
    } catch { setError(true); }
    finally { setBusy(false); }
  }
  return <span className="favorite-wrap">
    <button className="favorite-star" aria-label={'Favorite ' + recipe.name}
      aria-pressed={recipe.is_favorite} disabled={busy} onClick={save}>
      {recipe.is_favorite ? '★' : '☆'}
    </button>
    {error && <small role="alert">Save failed. Retry.</small>}
  </span>;
}
