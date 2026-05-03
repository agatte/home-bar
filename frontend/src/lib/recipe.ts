import type { RecipeIngredient } from '../types';

export function formatAmount(amount: number): string {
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

const TO_OZ: Record<string, number> = {
  cl: 0.33814,
  ml: 0.033814,
  part: 1.0,
  parts: 1.0,
  tsp: 0.1667,
  tbsp: 0.5,
  tblsp: 0.5,
  shot: 1.5,
  jigger: 1.5,
};

export function convertToOz(
  amount: number | null,
  unit: string | null,
): { amount: number | null; unit: string | null } {
  if (amount == null || !unit) return { amount, unit };
  const factor = TO_OZ[unit.toLowerCase()];
  if (factor == null) return { amount, unit };
  const oz = amount * factor;
  let rounded = Math.round(oz * 4) / 4;
  if (rounded === 0 && oz > 0) rounded = 0.25;
  return { amount: rounded, unit: 'oz' };
}

export function parseSteps(instructions: string, ingredients: RecipeIngredient[]): string[] {
  if (!instructions) return [];

  const numbered = instructions.split(/(?:^|\.\s+)(?=\d+[\.\)]\s|Step\s+\d)/i).filter(Boolean);
  if (numbered.length > 1) return numbered.map(s => s.replace(/^\d+[\.\)]\s*/, '').trim()).filter(Boolean);

  const sentences = instructions.split(/\.\s+/).filter(s => s.trim().length > 5);
  if (sentences.length > 1) return sentences.map(s => s.trim().replace(/\.$/, '') + '.');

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
        const { amount, unit } = convertToOz(ri.amount, ri.unit);
        const amt = amount != null ? `${formatAmount(amount)} ${unit || ''} `.trim() : '';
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
      nonGarnish.forEach((ri, idx) => {
        const { amount, unit } = convertToOz(ri.amount, ri.unit);
        const amt = amount != null ? `${formatAmount(amount)} ${unit || ''} `.trim() : '';
        const verb = idx === 0 ? 'Pour' : 'Add';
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
