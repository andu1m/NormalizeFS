import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { analyzeCompany, addToWatchlist } from '../data/api';
import { Supplier } from '../types';
import { SupplierHeader } from '../components/supplier-detail/SupplierHeader';
import { RiskRadarChart } from '../components/supplier-detail/RiskRadarChart';
import { DimensionCard } from '../components/supplier-detail/DimensionCard';
import { SignalTimeline } from '../components/supplier-detail/SignalTimeline';
import './Analyze.css';

export const Analyze: React.FC = () => {
  const navigate = useNavigate();

  const [name, setName] = useState('');
  const [country, setCountry] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Supplier | null>(null);

  const [watchlistState, setWatchlistState] = useState<'idle' | 'saving' | 'saved'>('idle');

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);
    setWatchlistState('idle');

    try {
      const report = await analyzeCompany(name.trim(), country.trim() || undefined);
      setResult(report);
    } catch (err: any) {
      setError(err.message ?? 'Analysis failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleAddToWatchlist = async () => {
    if (!result) return;
    setWatchlistState('saving');
    try {
      const saved = await addToWatchlist(result.name, result.country, result.countryName);
      setWatchlistState('saved');
      // Navigate to the persisted supplier detail page after a short delay
      setTimeout(() => navigate(`/suppliers/${saved.id}`), 800);
    } catch (err: any) {
      setError(err.message ?? 'Failed to add to watchlist.');
      setWatchlistState('idle');
    }
  };

  const noNewsWarning =
    result && result.signals.length === 0
      ? 'No news found for this company — scores are based on country baseline and financial data only.'
      : null;

  return (
    <div className="analyze-container">
      {/* Search form */}
      <div className="analyze-search-card">
        <h1 className="analyze-title">Analyze a Company</h1>
        <p className="analyze-subtitle">
          Run any company through the full supplier risk pipeline to get a multi-dimensional risk
          assessment.
        </p>

        <form className="analyze-form" onSubmit={handleAnalyze}>
          <div className="analyze-fields">
            <div className="analyze-field analyze-field--primary">
              <label htmlFor="company-name">Company name</label>
              <input
                id="company-name"
                type="text"
                placeholder="e.g. Siemens AG"
                value={name}
                onChange={e => setName(e.target.value)}
                disabled={loading}
                required
              />
            </div>

            <div className="analyze-field">
              <label htmlFor="country">
                Country <span className="analyze-field-hint">(optional — improves geopolitical scoring)</span>
              </label>
              <input
                id="country"
                type="text"
                placeholder="e.g. DE"
                value={country}
                onChange={e => setCountry(e.target.value)}
                disabled={loading}
                maxLength={3}
              />
            </div>
          </div>

          <button className="analyze-btn-primary" type="submit" disabled={loading || !name.trim()}>
            {loading ? 'Analyzing…' : 'Analyze'}
          </button>
        </form>
      </div>

      {/* Error */}
      {error && (
        <div className="analyze-error">{error}</div>
      )}

      {/* Loading skeleton */}
      {loading && (
        <div className="analyze-loading">
          <div className="analyze-spinner" />
          <p>Running pipeline — fetching news, financial data, and computing risk scores…</p>
        </div>
      )}

      {/* Results */}
      {result && !loading && (
        <div className="analyze-results">
          {/* Header with watchlist CTA */}
          <div className="analyze-results-header">
            <SupplierHeader supplier={result} />
            <div className="analyze-watchlist-cta">
              {watchlistState === 'saved' ? (
                <span className="analyze-watchlist-saved">In Watchlist ✓</span>
              ) : (
                <button
                  className="analyze-btn-watchlist"
                  onClick={handleAddToWatchlist}
                  disabled={watchlistState === 'saving'}
                >
                  {watchlistState === 'saving' ? 'Saving…' : '+ Add to Watchlist'}
                </button>
              )}
            </div>
          </div>

          {/* No news warning */}
          {noNewsWarning && (
            <div className="analyze-warning">{noNewsWarning}</div>
          )}

          {/* Risk profile */}
          <div className="sd-section">
            <h3 className="section-title">Risk Profile</h3>
            <div className="sd-risk-grid">
              <div className="sd-radar-col">
                <div className="sd-card">
                  <RiskRadarChart riskProfile={result.riskProfile} />
                </div>
              </div>
              <div className="sd-dimensions-col">
                <DimensionCard name="Financial" dimension={result.riskProfile.financial} supplierName={result.parentName || result.name} />
                <DimensionCard name="Operational" dimension={result.riskProfile.operational} supplierName={result.parentName || result.name} />
                <DimensionCard name="Reputational" dimension={result.riskProfile.reputational} supplierName={result.parentName || result.name} />
                <DimensionCard name="Compliance" dimension={result.riskProfile.compliance} supplierName={result.parentName || result.name} />
                <DimensionCard name="Geopolitical" dimension={result.riskProfile.geopolitical} supplierName={result.parentName || result.name} />
                <DimensionCard name="Cyber" dimension={result.riskProfile.cyber} supplierName={result.parentName || result.name} />
              </div>
            </div>
          </div>

          {/* Signal timeline */}
          {result.signals.length > 0 && (
            <div className="sd-section">
              <h3 className="section-title">Signal Timeline</h3>
              <p className="section-subtitle">News signals detected for this company.</p>
              <div className="sd-card">
                <SignalTimeline signals={result.signals} />
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
