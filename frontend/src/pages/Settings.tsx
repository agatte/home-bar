import { useState } from 'react';
import api from '../lib/api';

export default function Settings() {
  const [importing, setImporting] = useState(false);
  const [importStats, setImportStats] = useState<{
    imported: number;
    skipped: number;
    errors: number;
    total_fetched: number;
  } | null>(null);
  const [importError, setImportError] = useState('');

  const handleSeed = async () => {
    setImporting(true);
    setImportError('');
    setImportStats(null);
    try {
      const stats = await api.post<{
        imported: number;
        skipped: number;
        errors: number;
        total_fetched: number;
      }>('/api/seed/cocktaildb');
      setImportStats(stats);
    } catch (err: any) {
      setImportError(err.message);
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold text-slate-100 mb-6">Settings</h1>

      {/* Data Management */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-5 mb-4">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          Data Management
        </h2>
        <p className="text-sm text-slate-400 mb-4">
          Import cocktail recipes from TheCocktailDB. This fetches all available recipes,
          normalizes measurements, and deduplicates ingredients. Takes 2-5 minutes.
        </p>
        <button
          onClick={handleSeed}
          disabled={importing}
          className="px-4 py-2 bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium rounded-lg disabled:opacity-50 transition-colors"
        >
          {importing ? 'Importing... (this takes a few minutes)' : 'Seed from TheCocktailDB'}
        </button>

        {importStats && (
          <div className="mt-4 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-md">
            <p className="text-sm text-emerald-300 font-medium">Import complete!</p>
            <ul className="text-xs text-slate-400 mt-1 space-y-0.5">
              <li>Fetched: {importStats.total_fetched}</li>
              <li>Imported: {importStats.imported}</li>
              <li>Skipped (duplicates): {importStats.skipped}</li>
              {importStats.errors > 0 && (
                <li className="text-red-400">Errors: {importStats.errors}</li>
              )}
            </ul>
          </div>
        )}

        {importError && (
          <p className="mt-3 text-sm text-red-400">{importError}</p>
        )}
      </div>

      {/* App Info */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-5">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          About
        </h2>
        <dl className="text-sm space-y-2">
          <div className="flex justify-between">
            <dt className="text-slate-400">Version</dt>
            <dd className="text-slate-200">0.1.0</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-400">Backend</dt>
            <dd className="text-slate-200">FastAPI + SQLite</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-400">Port</dt>
            <dd className="text-slate-200">8001</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
