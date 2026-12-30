import { useState } from 'react';

interface Props {
  drink: { name: string; image_url?: string | null; color_hex?: string | null; glass_type?: string | null };
  className: string;
}

/** Keep a drink identifiable when a photo is missing or the LAN is offline. */
export default function DrinkImage({ drink, className }: Props) {
  const [failed, setFailed] = useState<string | null>(null);
  if (drink.image_url && failed !== drink.image_url) {
    return <img src={drink.image_url} alt="" loading="lazy" className={className}
      onError={() => setFailed(drink.image_url ?? null)} />;
  }

  const glass = drink.glass_type ?? '';
  const tall = /collins|highball|tall|beer/i.test(glass);
  const short = /rocks|old fashioned|tumbler|shot/i.test(glass);
  const tint = drink.color_hex || '#d6a456';
  return (
    <div aria-hidden className={`${className} grid place-items-center`}
      style={{ background: `radial-gradient(ellipse at 48% 38%, ${tint}55, transparent 75%), #211a18` }}>
      <svg viewBox="0 0 120 120" className="w-3/5 max-w-48" fill="none"
        stroke="#f8e4bf" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round">
        <circle cx="60" cy="60" r="54" opacity=".2" strokeWidth="1" />
        <circle cx="84" cy="31" r="13" stroke={tint} />
        <path d="M84 18v25M71 31h26M75 22l18 18M75 40l18-18" stroke={tint} opacity=".65" />
        {tall || short ? (
          <g transform={short ? 'translate(0 22) scale(1 .72)' : undefined}>
            <path d="M36 25h48l-5 69H41Z" />
            <path d="M41 46h38l-4 42H45Z" fill={tint} stroke="none" />
            <path d="M50 34l15 5-5 16-15-5ZM68 56l8 14-15 7-7-14Z" />
          </g>
        ) : (
          <>
            <path d="M23 34h74L60 70ZM60 70v23m-18 0h36" />
            <path d="M37 43h46L60 64Z" fill={tint} stroke="none" />
            <path d="M47 40 32 18" />
          </>
        )}
      </svg>
    </div>
  );
}
