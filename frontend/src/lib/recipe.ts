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

/** Keep the recipe's actual instructions, including short steps and durations. */
export function parseSteps(instructions: string): string[] {
  return instructions
    .replace(/(?:^|\n|(?<=[.!?])\s+)(?:step\s+)?\d+[.):]\s+/gi, '\n')
    .split(/\n+|(?<=[.!?])\s+(?=[A-Z])/)
    .map(step => step.trim())
    .filter(Boolean);
}
