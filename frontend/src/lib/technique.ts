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

// Matches "15 seconds", "10-15 seconds", "30 s", "20-second", "15 secs"
const DURATION_PATTERN = /(\d+)\s*(?:[-\u2013\u2014]\s*(\d+))?\s*(?:second|sec|s)\b/i;

export function detectTechnique(stepText: string): Technique | null {
  for (const rule of RULES) {
    if (rule.keyword.test(stepText)) {
      const match = stepText.match(DURATION_PATTERN);
      let durationSec = rule.defaultSec;
      if (match) {
        const hi = match[2] ? parseInt(match[2], 10) : parseInt(match[1], 10);
        if (hi > 0 && hi <= 300) durationSec = hi;
      }
      return { durationSec, label: rule.label };
    }
  }
  return null;
}
