import { Link } from 'react-router-dom';
import { useApi } from '../hooks/useApi';
import type { Recipe } from '../types';

interface CocktailOfTheDayProps {
  variant?: 'dark' | 'light';
  linkable?: boolean;
  onSelect?: (recipe: Recipe) => void;
}

export default function CocktailOfTheDay({
  variant = 'dark',
  linkable = true,
  onSelect,
}: CocktailOfTheDayProps) {
  const { data: recipe, loading } = useApi<Recipe>('/api/suggestions/cocktail-of-the-day');

  if (loading || !recipe) return null;

  const isLight = variant === 'light';
  const content = (
    <div
      className={`relative flex items-center gap-5 p-5 rounded-2xl overflow-hidden border transition-all duration-300 ${
        isLight ? '' : 'hover:border-[var(--gold-border)]'
      }`}
      style={
        isLight
          ? { background: '#fff', borderColor: '#e8e4de' }
          : undefined
      }
    >
      {!isLight && (
        <div className="absolute inset-0 border border-[var(--gold-border)] rounded-2xl pointer-events-none" />
      )}
      {recipe.image_url ? (
        <img
          src={recipe.image_url}
          alt={recipe.name}
          className="w-24 h-24 rounded-xl object-cover shrink-0"
        />
      ) : (
        <div
          className="w-24 h-24 rounded-xl shrink-0"
          style={{
            background: recipe.color_hex
              ? `${recipe.color_hex}30`
              : isLight
                ? '#f0ece6'
                : 'var(--bg-elevated)',
          }}
        />
      )}
      <div className="min-w-0 flex-1">
        <p
          className="text-xs uppercase tracking-[0.2em] mb-1.5"
          style={{ color: isLight ? '#a09890' : 'var(--gold)' }}
        >
          Featured Tonight
        </p>
        <h3
          className="text-2xl font-medium tracking-tight mb-1.5 truncate"
          style={{
            fontFamily: "'Playfair Display', Georgia, serif",
            color: isLight ? '#1a1a1a' : 'var(--text-primary)',
          }}
        >
          {recipe.name}
        </h3>
        <div className="flex items-center gap-2 text-xs">
          <span
            className="px-2.5 py-0.5 rounded-full capitalize"
            style={
              isLight
                ? { background: '#f0ece6', color: '#6b6560' }
                : { background: 'var(--bg-elevated)', color: 'var(--text-muted)' }
            }
          >
            {recipe.category}
          </span>
          {recipe.glass_type && (
            <span style={{ color: isLight ? '#a09890' : 'var(--text-muted)' }}>
              {recipe.glass_type}
            </span>
          )}
        </div>
      </div>
      <span
        className="text-2xl shrink-0"
        style={{ color: isLight ? '#d4af37' : 'var(--gold)' }}
      >
        &rarr;
      </span>
    </div>
  );

  if (onSelect) {
    return (
      <button
        onClick={() => onSelect(recipe)}
        className="w-full text-left cursor-pointer active:scale-[0.99] transition-transform"
      >
        {content}
      </button>
    );
  }

  if (!linkable) return content;

  return (
    <Link to={`/recipes/${recipe.slug}`} className="block cursor-pointer">
      {content}
    </Link>
  );
}
