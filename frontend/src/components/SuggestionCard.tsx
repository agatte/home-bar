import { Link } from 'react-router-dom';
import type { RecipeSuggestion } from '../types';
import IngredientStatusPill from './IngredientStatusPill';

interface SuggestionCardProps {
  suggestion: RecipeSuggestion;
}

export default function SuggestionCard({ suggestion }: SuggestionCardProps) {
  const { recipe, matched_count, total_required, missing_ingredients, truly_missing_count } = suggestion;
  const allMatched = truly_missing_count === 0;

  return (
    <Link
      to={`/recipes/${recipe.slug}`}
      className={`group relative rounded-2xl overflow-hidden cursor-pointer border transition-all duration-300 ${
        allMatched ? 'border-emerald-500/20 hover:border-emerald-500/40' : 'border-[var(--border-subtle)] hover:border-[var(--gold-border)]'
      }`}
      style={{ aspectRatio: '4/5' }}
    >
      {/* Image */}
      {recipe.image_url ? (
        <img src={recipe.image_url} alt={recipe.name}
          className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105" loading="lazy" />
      ) : (
        <div className="absolute inset-0 bg-[var(--bg-elevated)]" />
      )}
      <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/30 to-transparent" />

      {/* Match indicator */}
      <div className="absolute top-4 left-4 z-10">
        <span className={`text-xs px-2.5 py-1 rounded-full backdrop-blur-sm font-mono ${
          allMatched
            ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
            : 'bg-white/10 text-white/60 border border-white/10'
        }`}>
          {matched_count}/{total_required}
        </span>
      </div>

      {/* Content */}
      <div className="absolute bottom-0 left-0 right-0 p-5 z-10">
        <h3 className="text-lg font-medium text-white mb-2 tracking-tight"
          style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
          {recipe.name}
        </h3>

        {missing_ingredients.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mt-2">
            {missing_ingredients.map((mi) => (
              <IngredientStatusPill
                key={mi.ingredient_id}
                status={mi.has_substitute ? 'substitute' : 'missing'}
                label={mi.ingredient_name}
                title={mi.has_substitute ? `Use ${mi.substitute_name}` : 'Missing'}
              />
            ))}
          </div>
        )}

        {allMatched && missing_ingredients.length === 0 && (
          <IngredientStatusPill status="have" label="Ready to make" />
        )}
      </div>
    </Link>
  );
}
