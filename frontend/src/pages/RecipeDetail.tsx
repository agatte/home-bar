import Favorite from '../components/Favorite';
import { useShopping } from '../hooks/useShopping';
import Glass from '../components/Glass';
import { useState, useMemo } from 'react';
import { useParams, Link, useLocation } from 'react-router-dom';
import type { Recipe, RecipeAvailability } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';
import { formatAmount, convertToOz, parseSteps } from '../lib/recipe';

type SimilarRecipe = { id: number; name: string; slug: string; image_url: string | null; category: string };

export default function RecipeDetail() {
  const { slug } = useParams<{ slug: string }>();
  return <Drink key={slug} slug={slug!} />;
}

function Drink({ slug }: { slug: string }) {
  const fromDiscover = useLocation().state?.from === 'Discover';
  const back = <Link className="bar-link mb-3" to={fromDiscover ? '/suggestions' : '/recipes'} replace>
    ← Back to {fromDiscover ? 'Discover' : 'Recipes'}
  </Link>;
  const [ignoreState, setIgnoreState] = useState<'idle' | 'pending' | 'failed'>('idle');
  const { data: recipe, loading, error, refetch } = useApi<Recipe>(`/api/recipes/${slug}`);
  const shopping = useShopping();
  const [servings, setServings] = useState(1);

  // Fetch availability and similar recipes once we have the recipe ID
  const { data: stock, loading: checking, error: stockError, refetch: refetchAvailability } = useApi<RecipeAvailability>(
    recipe ? `/api/recipes/${recipe.id}/availability?servings=${servings}` : ''
  );
  // Keep the last row heights while the next batch is checked. Drink is keyed by slug.
  const [previousStock, setPreviousStock] = useState<RecipeAvailability | null>(null);
  if (stock && stock !== previousStock) setPreviousStock(stock);
  const availability = checking ? previousStock : stock;
  const { data: similarData } = useApi<{ recipes: SimilarRecipe[] }>(
    recipe ? `/api/recipes/${recipe.id}/similar` : ''
  );

  const handleIgnoreIngredient = async (ingredientId: number) => {
    setIgnoreState('pending');
    try {
      await api.post('/api/preferences/ignored', { ingredient_id: ingredientId });
      setIgnoreState('idle');
      refetchAvailability();
    } catch { setIgnoreState('failed'); }
  };

  const steps = useMemo(() => recipe ? parseSteps(recipe.instructions) : [], [recipe]);
  const flavorTags = recipe?.flavors ?? [];
  const similar = similarData?.recipes || [];

  // A recipe can use the same ingredient for a pour and a garnish.
  const availMap = useMemo(() => {
    return new Map(availability?.ingredients.map(a => [a.line_id, a]));
  }, [availability]);

  // Drink color accent
  const accentColor = recipe?.color_hex || undefined;
  const needsReview = availability?.ingredients.some(i => i.status !== 'optional' && (i.status !== 'have' || (!i.staple && i.required_amount == null)));

  if (loading) return <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>;
  if (error) return <>{back}<p role="alert">{error} <button className="bar-link" onClick={refetch}>Retry</button></p></>;
  if (!recipe) return <p className="text-[var(--text-muted)] text-center py-20">Recipe not found</p>;

  const nonGarnish = recipe.ingredients?.filter(ri => !ri.is_garnish) || [];
  const garnishes = recipe.ingredients?.filter(ri => ri.is_garnish) || [];

  return (
    <div>
      {/* Subtle color tint from the drink */}
      {accentColor && (
        <div className="fixed top-0 left-1/2 -translate-x-1/2 w-full max-w-[800px] h-[400px] pointer-events-none z-0 opacity-30"
          style={{ background: `radial-gradient(ellipse, ${accentColor}15 0%, transparent 70%)` }} />
      )}

      {back}
      <div className="flex flex-col lg:flex-row gap-5 mb-7 relative z-10">
        <Glass drink={recipe} className="recipe-cover shrink-0" featured />
        <div className="flex flex-col justify-between flex-1 min-w-0">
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
              <div className="ml-auto"><Favorite recipe={recipe} onSave={refetch} /></div>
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
            <div className="batch-status" role="status">
            {checking && <span>Checking stock…</span>}
            {stockError && <p role="alert">Stock unavailable. <button className="bar-link" onClick={refetchAvailability}>Retry</button></p>}
            {!checking && availability && (
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1.5">
                  <span className={`w-2 h-2 rounded-full ${
                    !needsReview ? 'bg-emerald-400' : 'bg-amber-400'
                  }`} />
                  <span className="text-xs text-[var(--text-secondary)]">
                    {availability.truly_missing_count === 0
                      ? needsReview ? 'Review ingredient amounts or swaps' : availability.total_required ? 'In stock for ' + servings + (servings === 1 ? ' serving' : ' servings') : 'No required ingredients listed'
                      : `${availability.truly_missing_count} short for ${servings} serving${servings === 1 ? "" : "s"}`
                    }
                  </span>
                </div>
              </div>
            )}
            </div>
          </div>

          {/* Servings */}
          <div className="flex flex-wrap items-center gap-4 mt-6 pt-6 border-t border-[var(--border-subtle)]">
            <span className="text-xs uppercase tracking-widest text-[var(--text-muted)]">Servings</span>
            <div className="flex items-center gap-2">
              <button
                aria-label="Fewer servings" onClick={() => setServings(Math.max(1, servings - 1))}
                className="w-11 h-11 rounded-full border border-[var(--border)] flex items-center justify-center text-[var(--text-muted)] hover:border-[var(--gold-border)] hover:text-[var(--gold)] transition-all cursor-pointer text-sm"
              >
                &minus;
              </button>
              <span className="w-8 text-center font-mono text-lg" style={{ color: accentColor || 'var(--gold)' }}>{servings}</span>
              <button
                aria-label="More servings" onClick={() => setServings(Math.min(50, servings + 1))}
                className="w-11 h-11 rounded-full border border-[var(--border)] flex items-center justify-center text-[var(--text-muted)] hover:border-[var(--gold-border)] hover:text-[var(--gold)] transition-all cursor-pointer text-sm"
              >
                +
              </button>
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
            <p className="batch-note">Amounts for {servings} {servings === 1 ? 'drink' : 'drinks'}</p>
            {ignoreState === 'failed' && <p role="alert">Couldn’t ignore that ingredient. Try again.</p>}
            {shopping.failure && <p role="alert">Shopping list update failed. Try again.</p>}
            {shopping.error && <button className="bar-link" onClick={shopping.refetch}>Shopping list unavailable · Retry</button>}
            <ul className="space-y-0" aria-busy={checking} inert={checking}>
              {nonGarnish.map((ri) => {
                const scaledRaw = ri.amount != null ? ri.amount * servings : null;
                const { amount: scaledAmount, unit: displayUnit } = convertToOz(scaledRaw, ri.unit);
                const avail = availMap.get(ri.id);
                const saved = shopping.items.some(item => item.id === ri.ingredient_id);
                const statusDot =
                  avail?.status === 'have' ? 'bg-emerald-400'
                  : avail?.status === 'substitute' ? 'bg-amber-400'
                  : avail?.status === 'rare' ? 'bg-stone-500'
                  : avail?.status === 'ignored' ? 'bg-stone-600'
                  : avail?.status === 'missing' ? 'bg-red-400'
                  : '';
                const dimmed = avail?.status === 'rare' || avail?.status === 'ignored';

                return (
                  <li key={ri.id} className="flex items-center justify-between py-3 border-b border-[var(--border-subtle)] last:border-0">
                    <div className="flex items-center gap-2.5 min-w-0 stock-line">
                      {avail && <span className={`w-2 h-2 rounded-full shrink-0 ${statusDot}`}
                        title={
                          avail.status === 'substitute' ? `Use ${avail.substitute_name}`
                          : avail.status === 'rare' ? 'Not stocked · Rarely used'
                          : avail.status === 'ignored' ? 'On your ignore list'
                          : avail.status
                        } />}
                      <div className="min-w-0">
                        <span className={`text-sm ${dimmed ? 'text-[var(--text-muted)]' : 'text-[var(--text-primary)]'}`}>
                          {ri.original_text?.toLowerCase().includes('juice of') ? 'Juice of ' + ri.ingredient_name : ri.ingredient_name}
                        </span>
                        {avail?.staple && <p className="text-sm text-emerald-200">On hand · No stock needed</p>}
                        {avail?.status === 'have' && !avail.staple && <p className="text-sm text-emerald-200">
                          {avail.bottles?.map(b => b.name + ' #' + b.id).join(' + ')}
                          {avail.required_amount == null && ' · Check quantity manually'}
                        </p>}
                        {ri.is_optional && <p className="text-sm text-[var(--text-muted)]">Optional{avail ? avail.in_stock ? ' · Stocked' : ' · Not stocked' : ''}</p>}
                        {avail?.status === 'substitute' && avail.substitute_name && (
                          <p className="text-sm text-amber-200 mt-0.5">
                            {avail.adjusted ? 'Adjusted pour' : 'Check swap'} · {avail.substitute_name}
                            {avail.substitute_notes && <span className="text-[var(--text-muted)]"> — {avail.substitute_notes}</span>}
                          </p>
                        )}
                        {avail?.status === 'rare' && (
                          <p className="text-xs text-[var(--text-muted)] italic mt-0.5">Not stocked · Rarely used</p>
                        )}
                        {avail?.status === 'ignored' && (
                          <p className="text-xs text-[var(--text-muted)] italic mt-0.5">Not stocked · On your ignore list</p>
                        )}
                        {avail?.status === 'missing' && <p className="text-sm text-amber-200">
                          {avail.in_stock && avail.short_amount ? 'Short by ≈ ' + Number(avail.short_amount.toFixed(2)) + ' ' + (avail.stock_unit === 'count' ? 'items' : avail.stock_unit) : 'Not stocked'}
                        </p>}
                        {avail && !['have', 'optional'].includes(avail.status) &&
                          <Link className="bar-link" to={'/inventory?find=' + encodeURIComponent(ri.ingredient_name)}>Check My Bar ›</Link>}
                        {avail && avail.status !== 'have' && !avail.staple && !shopping.error && (
                          <button className="save-ingredient" disabled={shopping.loading || shopping.busy}
                            aria-pressed={saved} onClick={() => shopping.change(ri.ingredient_id, !saved)}>
                            {saved ? '✓ On shopping list' : '+ Shopping list'}
                          </button>
                        )}
                        {avail?.status === 'missing' && (
                          <button
                            onClick={() => handleIgnoreIngredient(ri.ingredient_id)}
                            disabled={ignoreState === 'pending'}
                            className="block min-h-11 text-sm text-[var(--text-muted)] hover:text-[var(--text-secondary)] underline underline-offset-2 py-1 cursor-pointer"
                            title="Treat as optional in all recipes"
                          >
                            Ignore for me
                          </button>
                        )}
                      </div>
                    </div>
                    <span className={`text-sm font-mono ml-4 shrink-0 ${dimmed ? 'opacity-50' : ''}`}
                      style={{ color: accentColor || 'var(--gold)' }}>
                      {scaledAmount != null && formatAmount(scaledAmount)}
                      {displayUnit && <span className="text-[var(--text-muted)] ml-1 text-xs">{displayUnit}</span>}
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
                      {availability && (availMap.get(ri.id)?.in_stock ? ' · Stocked' : ' · Not stocked')}
                      {ri.is_optional && ' · Optional'}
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
                to={`/recipes/${r.slug}`} state={{ from: fromDiscover ? "Discover" : "Recipes" }}
                className="group relative rounded-xl overflow-hidden border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-all duration-300 cursor-pointer"
                style={{ aspectRatio: '3/4' }}
              >
                <Glass drink={r} className="absolute inset-0 w-full h-full" />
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
