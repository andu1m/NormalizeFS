import React, { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlternativesResponse, InternalAlternative, LLMSuggestion, Supplier } from '../../types';
import { fetchAlternatives, analyzeCompany, addToWatchlist } from '../../data/api';
import {
  ShieldCheck, ExternalLink, ArrowRight, Loader, RefreshCw,
  AlertTriangle, Building2, Zap
} from 'lucide-react';
import './AlternativesPanel.css';

interface AlternativesPanelProps {
  supplierId: string;
  supplierName: string;
}

const RISK_COLOR: Record<string, string> = {
  low: 'var(--color-success)',
  medium: 'var(--color-warning)',
  high: 'var(--color-danger)',
  critical: 'var(--color-critical)',
};

const RiskBadge: React.FC<{ label: string }> = ({ label }) => (
  <span className="alt-risk-badge" style={{ color: RISK_COLOR[label] ?? 'inherit' }}>
    {label.toUpperCase()}
  </span>
);

// ---------------------------------------------------------------------------
// Internal alternative card
// ---------------------------------------------------------------------------
const InternalCard: React.FC<{ alt: InternalAlternative }> = ({ alt }) => {
  const navigate = useNavigate();
  return (
    <div className="alt-card alt-card--internal" onClick={() => navigate(`/suppliers/${alt.id}`)}>
      <div className="alt-card-icon">
        <ShieldCheck size={18} />
      </div>
      <div className="alt-card-body">
        <div className="alt-card-name">{alt.name}</div>
        {alt.parentName && alt.parentName !== alt.name && (
          <div className="alt-card-parent">{alt.parentName}</div>
        )}
        <div className="alt-card-meta">
          <RiskBadge label={alt.overallLabel} />
          {alt.countryName && <span className="alt-card-country">{alt.countryName}</span>}
        </div>
      </div>
      <div className="alt-card-cta">
        <ArrowRight size={16} />
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// LLM suggestion card (with inline Analyze)
// ---------------------------------------------------------------------------
const SuggestionCard: React.FC<{ suggestion: LLMSuggestion }> = ({ suggestion }) => {
  const navigate = useNavigate();
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<Supplier | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [addedId, setAddedId] = useState<string | null>(null);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    setError(null);
    try {
      const report = await analyzeCompany(suggestion.name);
      setResult(report);
    } catch (e: any) {
      setError(e.message ?? 'Analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleAddToWatchlist = async () => {
    if (!result) return;
    setAdding(true);
    setError(null);
    try {
      // addToWatchlist persists the company, runs the pipeline, and returns a
      // proper SupplierReport with a stable "watched-N" id in _cached_reports.
      const persisted = await addToWatchlist(suggestion.name);
      setAddedId(persisted.id);
      navigate(`/suppliers/${persisted.id}`);
    } catch (e: any) {
      setError(e.message ?? 'Failed to add to watchlist');
      setAdding(false);
    }
  };

  return (
    <div className="alt-card alt-card--suggestion">
      <div className="alt-card-icon alt-card-icon--llm">
        <Zap size={18} />
      </div>
      <div className="alt-card-body">
        <div className="alt-card-name">{suggestion.name}</div>
        <div className="alt-card-rationale">{suggestion.rationale}</div>

        {suggestion.website && (
          <a
            className="alt-card-website"
            href={suggestion.website.startsWith('http') ? suggestion.website : `https://${suggestion.website}`}
            target="_blank"
            rel="noopener noreferrer"
            onClick={e => e.stopPropagation()}
          >
            <ExternalLink size={12} />
            {suggestion.website.replace(/^https?:\/\//, '')}
          </a>
        )}

        {/* Inline analysis result */}
        {result && (
          <div className="alt-card-result">
            <RiskBadge label={result.riskProfile.overallLabel} />
            <span className="alt-card-result-score">
              Score: {(result.riskProfile.overall * 100).toFixed(0)}/100
            </span>
            <button
              className="alt-btn alt-btn--ghost"
              onClick={handleAddToWatchlist}
              disabled={adding || !!addedId}
              title="Save to watchlist and view the full report"
            >
              {adding
                ? <><Loader size={12} className="alt-spin" /> Saving…</>
                : <><ArrowRight size={12} /> View full report</>}
            </button>
          </div>
        )}

        {error && (
          <div className="alt-card-error">
            <AlertTriangle size={12} /> {error}
          </div>
        )}
      </div>

      <div className="alt-card-cta">
        {!result && (
          <button
            className="alt-btn alt-btn--analyze"
            onClick={handleAnalyze}
            disabled={analyzing}
            title="Run full risk analysis on this company"
          >
            {analyzing ? (
              <><Loader size={13} className="alt-spin" /> Analyzing…</>
            ) : (
              <>Analyze</>
            )}
          </button>
        )}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------------------
// Main panel
// ---------------------------------------------------------------------------
export const AlternativesPanel: React.FC<AlternativesPanelProps> = ({ supplierId, supplierName }) => {
  const [data, setData] = useState<AlternativesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchAlternatives(supplierId);
      setData(res);
    } catch (e: any) {
      setError(e.message ?? 'Failed to load alternatives');
    } finally {
      setLoading(false);
    }
  }, [supplierId]);

  useEffect(() => { load(); }, [load]);

  const hasInternal = (data?.internal?.length ?? 0) > 0;
  const hasSuggestions = (data?.suggestions?.length ?? 0) > 0;
  const isEmpty = !loading && data && !hasInternal && !hasSuggestions;

  return (
    <div className="alt-panel">
      {/* Header */}
      <div className="alt-panel-header">
        <div className="alt-panel-header-text">
          <AlertTriangle size={16} className="alt-panel-alert-icon" />
          <span>
            <strong>{supplierName}</strong> is flagged as high risk. Consider these alternatives.
          </span>
        </div>
        <button className="alt-btn alt-btn--ghost alt-btn--refresh" onClick={load} title="Refresh">
          <RefreshCw size={14} />
        </button>
      </div>

      {loading && (
        <div className="alt-loading">
          <Loader size={20} className="alt-spin" />
          <span>Loading alternatives…</span>
        </div>
      )}

      {error && (
        <div className="alt-error">
          <AlertTriangle size={14} /> {error}
        </div>
      )}

      {!loading && !error && (
        <>
          {/* Tier 1 — From portfolio */}
          {hasInternal && (
            <div className="alt-section">
              <div className="alt-section-label">
                <Building2 size={14} />
                From your supplier portfolio
              </div>
              <div className="alt-cards">
                {data!.internal.map(alt => (
                  <InternalCard key={alt.id} alt={alt} />
                ))}
              </div>
            </div>
          )}

          {/* Tier 2 — LLM suggestions */}
          {hasSuggestions && (
            <div className="alt-section">
              <div className="alt-section-label">
                <Zap size={14} />
                Industry suggestions
                <span className="alt-section-hint">AI-generated · click Analyze for a full risk score</span>
              </div>
              <div className="alt-cards">
                {data!.suggestions.map((s, i) => (
                  <SuggestionCard key={i} suggestion={s} />
                ))}
              </div>
            </div>
          )}

          {isEmpty && (
            <div className="alt-empty">
              No alternative suggestions available for this supplier category.
            </div>
          )}
        </>
      )}
    </div>
  );
};
