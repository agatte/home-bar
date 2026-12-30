import { memo } from 'react';
import Favorite from './Favorite';
import { Link } from 'react-router-dom';
import type { RecipeSuggestion } from '../types';
import Glass from './Glass';

function SuggestionCard({ suggestion: s, onSave }: { suggestion: RecipeSuggestion; onSave: () => void }) {
  const { recipe, truly_missing_count: missing } = s;
  const summary = s.reasons ?? [];
  return (
    <div className="bar-row">
    <Link id={'drink-' + recipe.id} to={'/recipes/' + recipe.slug} state={{ from: 'Discover' }} className="drink-link">
      <Glass drink={recipe} className="row-art" />
      <span className="flex-1 min-w-0">
        <span className="bar-name">{recipe.name}</span>
        <small>{summary.join(' · ') || recipe.flavors?.slice(0, 3).join(' · ') || s.ingredient_names?.slice(0, 3).join(' · ') || recipe.category}</small>
      </span>
      <span className={summary.length ? 'check-stock' : 'in-stock'}>
        {missing ? missing + ' short' : s.availability === 'swap' ? 'With swap' : summary.length ? 'Review' : 'Can make'}
      </span>
    </Link>
    <Favorite recipe={recipe} onSave={onSave} />
    </div>
  );
}

export default memo(SuggestionCard);
