import { useLayoutEffect } from 'react';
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

export default function App() {
  const browse = useBrowseState();
  const { pathname } = useLocation();
  useLayoutEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return (
    <Browse.Provider value={browse}>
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
      </Routes>
    </Browse.Provider>
  );
}
