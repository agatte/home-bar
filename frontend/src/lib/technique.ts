export interface Technique {
  durationSec: number;
  label: string;
}

interface Rule {
  keyword: RegExp;
  defaultSec: number;
  label: string;
}

const RULES: Rule[] = [
  { keyword: /\bshak(e|ing)\b/i, defaultSec: 15, label: 'Shake' },
  { keyword: /\bstir(ring)?\b/i, defaultSec: 30, label: 'Stir' },
  { keyword: /\bblend(ing)?\b/i, defaultSec: 20, label: 'Blend' },
  { keyword: /\bmuddl(e|ing)\b/i, defaultSec: 10, label: 'Muddle' },
];

// Use the upper bound of ranges, including "10–15 seconds" and "10-second".
const DURATION = /\b(\d+)\s*(?:[-–—]\s*(\d+))?\s*-?\s*(seconds?|secs?|s|minutes?|mins?)\b/i;

export function detectTechnique(text: string): Technique | null {
  const rule = RULES.find(r => r.keyword.test(text));
  const match = text.match(DURATION);
  if (match) {
    const seconds = Number(match[2] ?? match[1]) * (/^m/i.test(match[3]) ? 60 : 1);
    if (seconds > 0 && seconds <= 3600) return { label: rule?.label ?? 'Wait', durationSec: seconds };
    return null;
  }
  return rule ? { label: rule.label, durationSec: rule.defaultSec } : null;
}
