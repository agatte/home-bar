import { useState, useMemo } from 'react';
import { useParams, Link } from 'react-router-dom';
import type { Recipe, RecipeAvailability, RecipeIngredient } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

function formatAmount(amount: number): string {
  if (Number.isInteger(amount)) return String(amount);
  const frac = amount % 1;
  const whole = Math.floor(amount);
  const fractions: Record<string, string> = {
    '0.25': '\u00BC', '0.33': '\u2153', '0.5': '\u00BD',
    '0.67': '\u2154', '0.75': '\u00BE',
  };
  const fracStr = fractions[frac.toFixed(2)];
  if (fracStr) return whole > 0 ? `${whole}${fracStr}` : fracStr;
  return amount.toFixed(1);
}

function parseSteps(instructions: string, ingredients: RecipeIngredient[]): string[] {
  if (!instructions) return [];

  // Try splitting on numbered patterns first: "1.", "1)", "Step 1"
  const numbered = instructions.split(/(?:^|\.\s+)(?=\d+[\.\)]\s|Step\s+\d)/i).filter(Boolean);
  if (numbered.length > 1) return numbered.map(s => s.replace(/^\d+[\.\)]\s*/, '').trim()).filter(Boolean);

  // Fall back to splitting on sentence endings
  const sentences = instructions.split(/\.\s+/).filter(s => s.trim().length > 5);
  if (sentences.length > 1) return sentences.map(s => s.trim().replace(/\.$/, '') + '.');

  // If instructions are too short/vague (<50 chars), generate steps from ingredients
  const nonGarnish = ingredients.filter(ri => !ri.is_garnish && !ri.is_optional);
  const garnishes = ingredients.filter(ri => ri.is_garnish);
  const isLayered = instructions.toLowerCase().includes('layer');
  const isShaken = instructions.toLowerCase().includes('shake');
  const isStirred = instructions.toLowerCase().includes('stir');
  const isBlended = instructions.toLowerCase().includes('blend');

  if (instructions.trim().length < 50 && nonGarnish.length >= 2) {
    const steps: string[] = [];

    if (isLayered) {
      steps.push('Layer ingredients in order from heaviest to lightest (syrups and liqueurs first, spirits last).');
      nonGarnish.forEach(ri => {
        const amt = ri.amount != null ? `${formatAmount(ri.amount)} ${ri.unit || ''} `.trim() : '';
        steps.push(`Pour ${amt}${amt ? ' ' : ''}${ri.ingredient_name} slowly over the back of a spoon.`);
      });
    } else if (isShaken) {
      steps.push('Add all ingredients to a cocktail shaker with ice.');
      steps.push('Shake vigorously for 10-15 seconds until well chilled.');
      steps.push('Strain into your glass.');
    } else if (isBlended) {
      steps.push('Add all ingredients to a blender with ice.');
      steps.push('Blend until smooth.');
      steps.push('Pour into your glass.');
    } else if (isStirred) {
      steps.push('Add all ingredients to a mixing glass with ice.');
      steps.push('Stir gently for 20-30 seconds until chilled and diluted.');
      steps.push('Strain into your glass.');
    } else {
      // Generic build steps
      nonGarnish.forEach((ri, idx) => {
        const amt = ri.amount != null ? `${formatAmount(ri.amount)} ${ri.unit || ''} `.trim() : '';
        const verb = idx === 0 ? 'Pour' : ri.ingredient_name.toLowerCase().includes('soda') || ri.ingredient_name.toLowerCase().includes('tonic') || ri.ingredient_name.toLowerCase().includes('juice') ? 'Add' : 'Add';
        steps.push(`${verb} ${amt}${amt ? ' ' : ''}${ri.ingredient_name}.`);
      });
      steps.push('Stir gently to combine.');
    }

    if (garnishes.length > 0) {
      steps.push(`Garnish with ${garnishes.map(g => g.ingredient_name.toLowerCase()).join(' and ')}.`);
    }

    return steps;
  }

  return [instructions];
}

function inferFlavorProfile(ingredients: RecipeIngredient[]): string[] {
  const tags: string[] = [];
  const names = ingredients.map(ri => ri.ingredient_name.toLowerCase());
  const hasAny = (keywords: string[]) => names.some(n => keywords.some(k => n.includes(k)));

  if (hasAny(['lemon', 'lime', 'grapefruit', 'citrus'])) tags.push('Sour');
  if (hasAny(['syrup', 'sugar', 'grenadine', 'liqueur', 'honey', 'agave'])) tags.push('Sweet');
  if (hasAny(['bitters', 'campari', 'fernet', 'cynar'])) tags.push('Bitter');
  if (hasAny(['soda', 'tonic', 'ginger beer', 'ginger ale', 'sparkling'])) tags.push('Refreshing');
  if (hasAny(['cream', 'milk', 'egg', 'coconut cream', 'baileys'])) tags.push('Creamy');
  if (hasAny(['coffee', 'espresso', 'kahlua'])) tags.push('Coffee');

  // "Strong" if mostly spirits (>50% of non-garnish ingredients are spirits/liqueurs)
  const spiritCount = names.filter(n =>
    ['vodka', 'gin', 'rum', 'tequila', 'whiskey', 'bourbon', 'scotch', 'brandy', 'cognac', 'mezcal', 'absinthe'].some(s => n.includes(s))
  ).length;
  const nonGarnish = ingredients.filter(ri => !ri.is_garnish).length;
  if (nonGarnish > 0 && spiritCount / nonGarnish > 0.4) tags.push('Strong');

  return tags;
}

type SimilarRecipe = { id: number; name: string; slug: string; image_url: string | null; category: string };

export default function RecipeDetail() {
  const { slug } = useParams<{ slug: string }>();
  const { data: recipe, loading, error, refetch } = useApi<Recipe>(`/api/recipes/${slug}`);
  const [servings, setServings] = useState(1);

  // Fetch availability and similar recipes once we have the recipe ID
  const { data: availability } = useApi<RecipeAvailability>(
    recipe ? `/api/recipes/${recipe.id}/availability` : ''
  );
  const { data: similarData } = useApi<{ recipes: SimilarRecipe[] }>(
    recipe ? `/api/recipes/${recipe.id}/similar` : ''
  );

  const toggleFavorite = async () => {
    if (!recipe) return;
    await api.post(`/api/recipes/${recipe.id}/favorite`);
    refetch();
  };

  const steps = useMemo(() => recipe ? parseSteps(recipe.instructions, recipe.ingredients || []) : [], [recipe]);
  const flavorTags = useMemo(() => recipe?.ingredients ? inferFlavorProfile(recipe.ingredients) : [], [recipe]);
  const similar = similarData?.recipes || [];

  // Build availability lookup by ingredient_id
  const availMap = useMemo(() => {
    if (!availability) return new Map();
    return new Map(availability.ingredients.map(a => [a.ingredient_id, a]));
  }, [availability]);

  // Drink color accent
  const accentColor = recipe?.color_hex || undefined;

  if (loading) return <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>;
  if (error) return <p className="text-red-400 text-center py-20">{error}</p>;
  if (!recipe) return <p className="text-[var(--text-muted)] text-center py-20">Recipe not found</p>;

  const nonGarnish = recipe.ingredients?.filter(ri => !ri.is_garnish) || [];
  const garnishes = recipe.ingredients?.filter(ri => ri.is_garnish) || [];

  return (
    <div>
      {/* Subtle color tint from the drink */}
      {accentColor && (
        <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] pointer-events-none z-0 opacity-30"
          style={{ background: `radial-gradient(ellipse, ${accentColor}15 0%, transparent 70%)` }} />
      )}

      {/* Back link */}
      <Link to="/recipes" className="inline-flex items-center gap-2 text-sm text-[var(--text-muted)] hover:text-[var(--text-secondary)] mb-8 transition-colors cursor-pointer relative z-10">
        <span>&larr;</span> Back to recipes
      </Link>

      {/* Header: Image + Title side by side */}
      <div className="flex flex-col lg:flex-row gap-8 mb-10 relative z-10">
        {recipe.image_url && (
          <div className="lg:w-80 shrink-0">
            <div className="relative rounded-2xl overflow-hidden aspect-square"
              style={{ border: `1px solid ${accentColor ? accentColor + '30' : 'var(--border-subtle)'}` }}>
              <img src={recipe.image_url} alt={recipe.name} className="w-full h-full object-cover" />
              <div className="absolute inset-x-0 bottom-0 h-1/3 bg-gradient-to-t from-black/40 to-transparent" />
            </div>
          </div>
        )}

        <div className="flex flex-col justify-between flex-1">
          <div>
            {/* Tags row: category + glass + flavor */}
            <div className="flex flex-wrap items-center gap-2 mb-4">
              <span className="text-xs px-3 py-1 rounded-full capitalize tracking-wide"
                style={{
                  border: `1px solid ${accentColor ? accentColor + '40' : 'var(--gold-border)'}`,
                  color: accentColor || 'var(--gold)',
                }}>
                {recipe.category}
              </span>
              {recipe.glass_type && (
                <span className="text-xs px-3 py-1 border border-[var(--border)] text-[var(--text-muted)] rounded-full">
                  {recipe.glass_type}
                </span>
              )}
              {flavorTags.map(tag => (
                <span key={tag} className="text-xs px-2.5 py-1 bg-[var(--bg-elevated)] text-[var(--text-muted)] rounded-full">
                  {tag}
                </span>
              ))}
              <button
                onClick={toggleFavorite}
                className={`ml-auto text-2xl transition-all duration-200 cursor-pointer ${
                  recipe.is_favorite ? 'text-[var(--gold)] drop-shadow-lg' : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                }`}
              >
                {recipe.is_favorite ? '\u2605' : '\u2606'}
              </button>
            </div>

            <h1 className="text-4xl lg:text-5xl font-medium text-[var(--text-primary)] mb-3 tracking-tight"
              style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
              {recipe.name}
            </h1>

            <p className="text-[var(--text-muted)] text-sm">
              {recipe.ingredients?.length} ingredients
              {recipe.times_made > 0 && <span> &middot; Made {recipe.times_made} time{recipe.times_made !== 1 ? 's' : ''}</span>}
            </p>

            {/* Availability summary */}
            {availability && (
              <div className="mt-3 flex items-center gap-3">
                <div className="flex items-center gap-1.5">
                  <span className={`w-2 h-2 rounded-full ${
                    availability.truly_missing_count === 0 ? 'bg-emerald-400' : 'bg-amber-400'
                  }`} />
                  <span className="text-xs text-[var(--text-secondary)]">
                    {availability.truly_missing_count === 0
                      ? 'You have everything'
                      : `You have ${availability.matched_count}/${availability.total_required} ingredients`
                    }
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Servings */}
          <div className="flex items-center gap-4 mt-6 pt-6 border-t border-[var(--border-subtle)]">
            <span className="text-xs uppercase tracking-widest text-[var(--text-muted)]">Servings</span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setServings(Math.max(1, servings - 1))}
                className="w-8 h-8 rounded-full border border-[var(--border)] flex items-center justify-center text-[var(--text-muted)] hover:border-[var(--gold-border)] hover:text-[var(--gold)] transition-all cursor-pointer text-sm"
              >
                &minus;
              </button>
              <span className="w-8 text-center font-mono text-lg" style={{ color: accentColor || 'var(--gold)' }}>{servings}</span>
              <button
                onClick={() => setServings(Math.min(50, servings + 1))}
                className="w-8 h-8 rounded-full border border-[var(--border)] flex items-center justify-center text-[var(--text-muted)] hover:border-[var(--gold-border)] hover:text-[var(--gold)] transition-all cursor-pointer text-sm"
              >
                +
              </button>
              {servings > 1 && (
                <span className="text-xs ml-1 px-2 py-0.5 rounded-full"
                  style={{ background: `${accentColor || 'var(--gold)'}15`, color: accentColor || 'var(--gold)' }}>
                  x{servings}
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Content: Ingredients + Instructions */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6 items-start relative z-10">
        {/* Ingredients */}
        <div className="lg:col-span-2">
          <div className="glass-card p-6">
            <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Ingredients</h2>
            <ul className="space-y-0">
              {nonGarnish.map((ri) => {
                const scaledAmount = ri.amount != null ? ri.amount * servings : null;
                const avail = availMap.get(ri.ingredient_id);
                const statusDot = avail
                  ? avail.status === 'have' ? 'bg-emerald-400' : avail.status === 'substitute' ? 'bg-amber-400' : 'bg-red-400'
                  : '';

                return (
                  <li key={ri.id} className="flex items-center justify-between py-3 border-b border-[var(--border-subtle)] last:border-0">
                    <div className="flex items-center gap-2.5 min-w-0">
                      {avail && <span className={`w-2 h-2 rounded-full shrink-0 ${statusDot}`}
                        title={avail.status === 'substitute' ? `Use ${avail.substitute_name}` : avail.status} />}
                      <div className="min-w-0">
                        <span className="text-sm text-[var(--text-primary)]">{ri.ingredient_name}</span>
                        {avail?.status === 'substitute' && avail.substitute_name && (
                          <p className="text-xs text-amber-400/70 mt-0.5">
                            Use {avail.substitute_name}
                            {avail.substitute_notes && <span className="text-[var(--text-muted)]"> — {avail.substitute_notes}</span>}
                          </p>
                        )}
                      </div>
                    </div>
                    <span className="text-sm font-mono ml-4 shrink-0"
                      style={{ color: accentColor || 'var(--gold)' }}>
                      {scaledAmount != null && formatAmount(scaledAmount)}
                      {ri.unit && <span className="text-[var(--text-muted)] ml-1 text-xs">{ri.unit}</span>}
                    </span>
                  </li>
                );
              })}
            </ul>

            {garnishes.length > 0 && (
              <>
                <div className="h-px bg-[var(--border)] my-4" />
                <h3 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-3">Garnish</h3>
                <ul className="space-y-2">
                  {garnishes.map((ri) => (
                    <li key={ri.id} className="text-sm text-[var(--text-muted)] italic">
                      {ri.ingredient_name}
                      {ri.is_optional && <span className="text-xs ml-2 not-italic">(optional)</span>}
                    </li>
                  ))}
                </ul>
              </>
            )}
          </div>
        </div>

        {/* Instructions — numbered steps */}
        <div className="lg:col-span-3">
          <div className="glass-card p-6">
            <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-6">How to Make</h2>
            {steps.length > 1 ? (
              <ol className="space-y-5">
                {steps.map((step, idx) => (
                  <li key={idx} className="flex gap-4">
                    <span className="text-lg font-mono shrink-0 w-6 text-right"
                      style={{ color: accentColor ? accentColor + '80' : 'var(--text-muted)' }}>
                      {idx + 1}
                    </span>
                    <p className="text-[var(--text-secondary)] leading-relaxed text-[15px] pt-0.5">{step}</p>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-[var(--text-secondary)] leading-relaxed text-[15px]">
                {recipe.instructions}
              </p>
            )}
          </div>

          {recipe.notes && (
            <div className="glass-card p-6 mt-4">
              <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-4">Notes</h2>
              <p className="text-sm text-[var(--text-muted)] leading-relaxed">{recipe.notes}</p>
            </div>
          )}
        </div>
      </div>

      {/* Similar cocktails */}
      {similar.length > 0 && (
        <div className="mt-14 relative z-10">
          <h2 className="text-2xl font-medium text-[var(--text-primary)] mb-6"
            style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
            You might also like
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {similar.map((r) => (
              <Link
                key={r.id}
                to={`/recipes/${r.slug}`}
                className="group relative rounded-xl overflow-hidden border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-all duration-300 cursor-pointer"
                style={{ aspectRatio: '3/4' }}
              >
                {r.image_url ? (
                  <img src={r.image_url} alt={r.name}
                    className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105" loading="lazy" />
                ) : (
                  <div className="absolute inset-0 bg-[var(--bg-elevated)]" />
                )}
                <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent" />
                <div className="absolute bottom-0 left-0 right-0 p-4 z-10">
                  <h3 className="text-sm font-medium text-white truncate"
                    style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
                    {r.name}
                  </h3>
                  <span className="text-xs text-white/50 capitalize">{r.category}</span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
