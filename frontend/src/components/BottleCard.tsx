import { useState } from 'react';
import type { Bottle } from '../types';
import api from '../lib/api';

interface BottleCardProps {
  bottle: Bottle;
  onUpdate?: () => void;
}

export default function BottleCard({ bottle, onUpdate }: BottleCardProps) {
  const [pct, setPct] = useState(bottle.current_amount_pct);
  const [saving, setSaving] = useState(false);

  const color = pct > 50 ? 'text-emerald-400' : pct > 20 ? 'text-amber-400' : 'text-red-400';
  const barColor = pct > 50 ? 'bg-emerald-500' : pct > 20 ? 'bg-amber-500' : 'bg-red-500';
  const isLow = pct <= bottle.low_stock_threshold;

  const handleSlider = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseInt(e.target.value, 10);
    setPct(val);
  };

  const handleSliderEnd = () => {
    setSaving(true);
    api.patch(`/api/bottles/${bottle.id}/stock`, { amount_pct: pct })
      .then(() => onUpdate?.())
      .catch(console.error)
      .finally(() => setSaving(false));
  };

  return (
    <div className={`bg-slate-800 rounded-lg p-4 border ${isLow ? 'border-red-500/50' : 'border-slate-700'} hover:border-slate-600 transition-colors`}>
      <div className="flex items-start justify-between mb-2">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-slate-200 truncate">{bottle.name}</h3>
          <p className="text-xs text-slate-500">{bottle.ingredient_name || 'Unknown'}</p>
          {bottle.brand && <p className="text-xs text-slate-600">{bottle.brand}</p>}
        </div>
        <span className={`text-sm font-mono font-bold ${color} shrink-0 ml-2`}>{pct}%</span>
      </div>

      {/* Stock bar */}
      <div className="relative mt-3">
        <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
          <div
            className={`h-full ${barColor} rounded-full transition-all duration-200`}
            style={{ width: `${pct}%` }}
          />
        </div>
        <input
          type="range"
          min={0}
          max={100}
          value={pct}
          onChange={handleSlider}
          onMouseUp={handleSliderEnd}
          onTouchEnd={handleSliderEnd}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        />
      </div>

      <div className="flex items-center justify-between mt-2">
        <span className="text-xs text-slate-600">{bottle.volume_ml}ml</span>
        {isLow && <span className="text-xs text-red-400 font-medium">Low stock</span>}
        {saving && <span className="text-xs text-slate-500">Saving...</span>}
      </div>
    </div>
  );
}
