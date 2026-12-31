import { isReachable } from './lib/api';
import { hasUpdate, subscribe } from './lib/install';
import { useLayoutEffect, useSyncExternalStore } from 'react';
import { Browse, useBrowseState } from './hooks/useBrowse';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Layout from './components/Layout';
import Inventory from './pages/Inventory';
import Recipes from './pages/Recipes';
import RecipeDetail from './pages/RecipeDetail';
import Settings from './pages/Settings';
import PartyPlanner from './pages/PartyPlanner';
import WhatCanIMake from './pages/WhatCanIMake';
import GuestMenu from './pages/GuestMenu';
import OrderQueue from './pages/OrderQueue';
import Bartender from './pages/Bartender';

function connectionEvents(refresh: () => void) {
  window.addEventListener('bar-connection', refresh);
  window.addEventListener('online', refresh);
  window.addEventListener('offline', refresh);
  return () => {
    window.removeEventListener('bar-connection', refresh);
    window.removeEventListener('online', refresh);
    window.removeEventListener('offline', refresh);
  };
}

function AppNotice() {
  const online = useSyncExternalStore(connectionEvents, isReachable);
  const update = useSyncExternalStore(subscribe, hasUpdate);
  if (online && !update) return null;
  return <div role="status" className="app-notice">
    {!online ? 'Offline · Check home Wi-Fi. Changes won’t be queued.' : <>
      <span>Update available. Finish your current task before reloading.</span>
      <button type="button" onClick={() => location.reload()}>Reload</button>
    </>}
  </div>;
}

export default function App() {
  const browse = useBrowseState();
  const { pathname } = useLocation();
  useLayoutEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return (
    <Browse.Provider value={browse}>
      {!/^\/menu\/?$/.test(pathname) && <AppNotice />}
      <Routes>
        {/* Guest menu — standalone, no Layout wrapper */}
        <Route path="/menu" element={<GuestMenu />} />

        {/* Bartender mode — chrome-less, touch-optimized focus view */}
        <Route path="/bartender" element={<Bartender />} />

        {/* Host app — wrapped in Layout */}
        <Route element={<Layout />}>
          <Route path="/" element={<Navigate to="/suggestions" replace />} />
          <Route path="/inventory" element={<Inventory />} />
          <Route path="/recipes" element={<Recipes />} />
          <Route path="/recipes/:slug" element={<RecipeDetail />} />
          <Route path="/suggestions" element={<WhatCanIMake />} />
          <Route path="/orders" element={<OrderQueue />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/plan" element={<PartyPlanner />} />
        </Route>
        <Route path="*" element={<Navigate to="/suggestions" replace />} />
      </Routes>
    </Browse.Provider>
  );
}
