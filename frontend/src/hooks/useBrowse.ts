import { createContext, useContext, useLayoutEffect, useRef, useState } from 'react';

export function useBrowseState() {
  const [search, changeSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [favOnly, setFavOnly] = useState(false);
  const [flavor, setFlavor] = useState('');
  const [gallery, setGallery] = useState(false);
  const [makeable, setMakeable] = useState(false);
  const [spirit, setSpirit] = useState<string | null>(null);
  const [glassType, setGlassType] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState('name');
  const [showFilters, setShowFilters] = useState(false);
  const [missing, setMissing] = useState<number | null>(null);
  const [pick, setPick] = useState<number | null>(null);
  const [shopping, setShopping] = useState(false);
  const positions = useRef(new Map<string, { y: number; focus: string; count: number }>());
  function setSearch(value: string) {
    positions.current.clear();
    changeSearch(value);
  }
  function clearFilters() {
    setSearch(''); setCategory('all'); setFavOnly(false); setFlavor(''); setMakeable(false);
    setSpirit(null); setGlassType(null); setSortBy('name'); setMissing(null); setPick(null);
  }
  return { search, setSearch, category, setCategory, favOnly, setFavOnly, makeable, setMakeable,
    flavor, setFlavor, clearFilters, gallery, setGallery,
    spirit, setSpirit, glassType, setGlassType, sortBy, setSortBy, showFilters, setShowFilters,
    missing, setMissing, pick, setPick, shopping, setShopping, positions };
}

export const Browse = createContext<ReturnType<typeof useBrowseState> | null>(null);

export function useBrowse() {
  const state = useContext(Browse);
  if (!state) throw new Error('Missing browse state');
  return state;
}

// Remember only the two lists, in memory. Wait for async rows before restoring.
export function useListPosition(key: string, loaded: boolean, count: number, more?: () => void) {
  const { positions } = useBrowse();
  const restored = useRef(false);
  const size = useRef(0);
  useLayoutEffect(() => {
    size.current = count;
    if (restored.current || !loaded) return;
    const saved = positions.current.get(key);
    if (saved && saved.count > count && more) { more(); return; }
    restored.current = true;
    if (saved) {
      window.scrollTo(0, saved.y);
      document.getElementById(saved.focus)?.focus({ preventScroll: true });
    }
  }, [key, loaded, count, more, positions]);
  useLayoutEffect(() => {
    const store = positions.current;
    return () => {
      if (restored.current) store.set(key, { y: window.scrollY, focus: document.activeElement?.id || '', count: size.current });
    };
  }, [key, positions]);
}
