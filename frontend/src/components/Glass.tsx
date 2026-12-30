import { useState } from 'react';
import rocks from '../assets/rocks.svg';
import coupe from '../assets/coupe.svg';
import amber from '../assets/amber.svg';
import berry from '../assets/berry.svg';
import garden from '../assets/garden.svg';

import lemonade from '../assets/lemonade.jpg';
import shirley from '../assets/shirley-temple.jpg';
import mojito from '../assets/virgin-mojito.jpg';
import colada from '../assets/virgin-pina-colada.jpg';

const mocktails = new Map([
  ['lemonade', lemonade], ['shirley temple', shirley],
  ['virgin mojito', mojito], ['virgin pina colada', colada],
]);

type Drink = { name: string; category: string; glass_type?: string | null; image_url?: string | null };

export default function Glass({ drink, className, featured = false }: {
  drink: Drink; className: string; featured?: boolean;
}) {
  const [failed, setFailed] = useState('');
  const glass = drink.glass_type || '';
  const drawing = drink.category === 'mocktail' ? garden
    : /berry|clover|cosmopolitan|pink/i.test(drink.name) ? berry
    : /coupe|cocktail|martini|margarita/i.test(glass) ? coupe
    : /old fashioned|whisk|bourbon/i.test(drink.name) ? amber : rocks;
  const local = drink.category === 'mocktail' ? mocktails.get(drink.name.toLowerCase()) : undefined;
  const photo = drink.image_url && failed !== drink.image_url ? drink.image_url : local;
  return <img referrerPolicy="no-referrer" data-photo={!!photo} className={className + (photo ? ' object-cover rounded-xl' : ' object-contain')}
    src={photo || drawing} loading={featured ? 'eager' : 'lazy'} alt=""
    onError={photo && photo !== local ? () => setFailed(photo) : undefined} />;
}
