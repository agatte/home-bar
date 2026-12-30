import { useBrowse } from '../hooks/useBrowse';
import Icon from './Icon';

const flavors = ['Bitter', 'Citrus', 'Coffee', 'Creamy', 'Fruity', 'Herbal', 'Refreshing', 'Smoky',
  'Sour', 'Spicy', 'Strong', 'Sweet', 'Tropical'];

export default function DrinkSearch() {
  const { search, setSearch, flavor, setFlavor, favOnly, setFavOnly, category, setCategory } = useBrowse();
  return <>
    <label className="bar-search"><Icon name="search" />
      <input type="search" aria-label="Search drinks, ingredients or flavors" placeholder="Drink, ingredient or flavor"
        value={search} onChange={e => setSearch(e.target.value)} />
    </label>
    <div className="taste-controls">
      <select aria-label="Flavor" value={flavor} onChange={e => setFlavor(e.target.value)}>
        <option value="">All flavors</option>
        {flavors.map(label => <option key={label}>{label}</option>)}
      </select>
      <button aria-pressed={favOnly} onClick={() => setFavOnly(!favOnly)}>
        <span aria-hidden="true">★ </span>Favorites
      </button>
      <button aria-pressed={category === 'mocktail'} onClick={() => setCategory(category === 'mocktail' ? 'all' : 'mocktail')}>
        Zero proof
      </button>
    </div>
  </>;
}
