/**
 * ChatComponents — rich interactive UI blocks rendered inside AI chat messages.
 *
 * Each component maps to an SSE `component` event emitted by the backend after
 * a tool call resolves. The `onAction` callback allows components to trigger
 * follow-up chat messages or navigation.
 */
import React from 'react';
import {
  ExternalLink, Eye, Scale, Plus, CheckCircle, ArrowRight,
  TrendingUp, TrendingDown, Minus,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import './ChatComponents.css';

// ─── Types ───────────────────────────────────────────────────────────────────

export type ChatActionHandler = (action: ChatAction) => void;

export type ChatAction =
  | { type: 'send'; text: string }              // send a follow-up message
  | { type: 'navigate'; path: string };          // navigate to a page

interface Props {
  kind: string;
  payload: any;
  onAction: ChatActionHandler;
}

// ─── Risk helpers ─────────────────────────────────────────────────────────────

function riskColor(label: string): string {
  const map: Record<string, string> = {
    low: '#10b981', medium: '#f59e0b', high: '#ef4444', critical: '#dc2626',
  };
  return map[label] || 'var(--color-text-secondary)';
}

function scoreLabel(score: number): string {
  if (score < 25) return 'low';
  if (score < 50) return 'medium';
  if (score < 75) return 'high';
  return 'critical';
}

function TrendIcon({ trend }: { trend?: string }) {
  if (trend === 'improving') return <TrendingDown size={11} color="#10b981" />;
  if (trend === 'worsening') return <TrendingUp size={11} color="#ef4444" />;
  return <Minus size={11} color="var(--color-text-secondary)" />;
}

function ScoreBar({ score, label }: { score: number; label: string }) {
  return (
    <div className="cc-score-bar">
      <div className="cc-score-bar-track">
        <div
          className={`cc-score-bar-fill cc-score-bar-fill--${label}`}
          style={{ width: `${Math.min(100, score)}%` }}
        />
      </div>
    </div>
  );
}

function RiskBadge({ label, score }: { label?: string; score?: number }) {
  const l = label || (score !== undefined ? scoreLabel(score) : 'medium');
  return <span className={`cc-badge cc-badge--${l}`}>{l}</span>;
}

// ─── Supplier Profile Card ────────────────────────────────────────────────────

function SupplierProfileCard({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  const report = data.report || data;
  if (!report?.name) return null;

  const p = report.riskProfile || {};
  const dims = ['financial', 'operational', 'reputational', 'compliance', 'geopolitical', 'cyber'];
  const label = report.overallLabel || scoreLabel(report.overallScore || 0);

  return (
    <div className="cc-wrap">
      {data.alreadyInPortfolio && (
        <div style={{ fontSize: '0.72rem', color: '#f59e0b', marginBottom: 6 }}>
          ⚠️ Already in portfolio
        </div>
      )}
      <div className="cc-profile">
        <div className="cc-profile-header">
          <div>
            <div className="cc-profile-name">{report.parentName || report.name}</div>
            <div className="cc-profile-meta">
              {report.categoryLabel || report.category} · {report.countryName || report.country}
            </div>
          </div>
          <div className="cc-profile-score">
            <div className={`cc-profile-score-num cc-profile-score-num--${label}`}>
              {report.overallScore?.toFixed(1)}%
            </div>
            <RiskBadge label={label} />
          </div>
        </div>

        <div className="cc-profile-dims">
          {dims.map(dim => {
            const d = p[dim];
            if (!d) return null;
            const dl = scoreLabel(d.score);
            return (
              <div key={dim} className="cc-dim-row">
                <span className="cc-dim-label">{dim}</span>
                <ScoreBar score={d.score} label={dl} />
                <span className="cc-dim-val" style={{ color: riskColor(dl) }}>
                  {d.score?.toFixed(0)}%
                </span>
              </div>
            );
          })}
        </div>

        <div className="cc-profile-actions">
          {/* View Profile only works when the supplier is already saved to the portfolio */}
          {data.alreadyInPortfolio !== false ? (
            <button
              className="cc-btn cc-btn--primary"
              onClick={() => navigate(`/suppliers/${report.id || data.supplierId}`)}
            >
              <Eye size={12} /> View Profile
            </button>
          ) : (
            <span style={{ fontSize: '0.7rem', color: 'var(--color-text-secondary)', alignSelf: 'center' }}>
              💾 Add to watchlist to save &amp; view full profile
            </span>
          )}
          <button
            className={`cc-btn ${data.alreadyInPortfolio === false ? 'cc-btn--primary' : 'cc-btn--ghost'}`}
            onClick={() => onAction({ type: 'send', text: `Add ${report.parentName || report.name} to my watchlist` })}
          >
            <Plus size={12} /> {data.alreadyInPortfolio === false ? 'Save to Watchlist' : 'Watchlist'}
          </button>
          <button
            className="cc-btn cc-btn--outline"
            onClick={() => onAction({ type: 'send', text: `Compare ${report.parentName || report.name} with our highest risk suppliers` })}
          >
            <Scale size={12} /> Compare
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── Supplier Cards (search results) ─────────────────────────────────────────

function SupplierCards({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  const suppliers: any[] = data.suppliers || [];
  if (!suppliers.length) return null;

  return (
    <div className="cc-wrap">
      <div className="cc-cards-header">
        {data.total} supplier{data.total !== 1 ? 's' : ''} found
      </div>
      <div className="cc-cards-scroll">
        {suppliers.map((s: any) => {
          const label = s.overallLabel || scoreLabel(s.overallScore);
          return (
            <div key={s.id} className="cc-mini-card">
              <div className="cc-mini-card-info">
                <div className="cc-mini-card-name">{s.parentName || s.name}</div>
                <div className="cc-mini-card-sub">
                  {s.categoryLabel || s.category} · {s.countryName || s.country}
                </div>
              </div>
              <span
                className="cc-mini-card-score"
                style={{ color: riskColor(label) }}
              >
                {s.overallScore?.toFixed(1)}%
              </span>
              <RiskBadge label={label} />
              <div className="cc-mini-card-actions">
                <button
                  className="cc-btn cc-btn--ghost"
                  style={{ padding: '4px 8px' }}
                  onClick={() => navigate(`/suppliers/${s.id}`)}
                  title="View profile"
                >
                  <Eye size={12} />
                </button>
                <button
                  className="cc-btn cc-btn--outline"
                  style={{ padding: '4px 8px' }}
                  onClick={() => onAction({ type: 'send', text: `Analyze ${s.parentName || s.name}` })}
                  title="Analyze"
                >
                  <ArrowRight size={12} />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ─── Alternatives Panel ───────────────────────────────────────────────────────

function AlternativesPanel({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  const internal: any[] = data.internalAlternatives || [];
  const external: any[] = data.suggestedAlternatives || [];
  const target = data.targetSupplier;
  const notInPortfolio = data.notInPortfolio;

  return (
    <div className="cc-wrap">
      <div className="cc-alt-panel">
        <div className="cc-alt-header">
          <div className="cc-alt-header-title">
            {notInPortfolio
              ? `Alternatives for "${data.searchedFor || 'requested product'}"`
              : `Alternatives for ${target?.parentName || target?.name || 'supplier'}`}
          </div>
          {data.note && (
            <div className="cc-alt-header-note">{data.note}</div>
          )}
        </div>

        {/* Internal — only show if supplier was in portfolio */}
        {!notInPortfolio && (
          <div className="cc-alt-section">
            <div className="cc-alt-section-title">📁 In your portfolio</div>
            {internal.length === 0 ? (
              <div className="cc-alt-empty">No same-category alternatives in portfolio</div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 5 }}>
                {internal.map((s: any) => {
                  const label = s.overallLabel || scoreLabel(s.overallScore * 100);
                  return (
                    <div key={s.id} className="cc-mini-card">
                      <div className="cc-mini-card-info">
                        <div className="cc-mini-card-name">{s.parentName || s.name}</div>
                        <div className="cc-mini-card-sub">{s.countryName || s.country}</div>
                      </div>
                      <RiskBadge label={label} />
                      <button
                        className="cc-btn cc-btn--ghost"
                        style={{ padding: '4px 8px' }}
                        onClick={() => navigate(`/suppliers/${s.id}`)}
                      >
                        <Eye size={12} />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* External (LLM suggestions) */}
        <div className="cc-alt-section">
          <div className="cc-alt-section-title">
            {notInPortfolio ? '🔍 Recommended manufacturers to analyze' : '💡 Suggested externally'}
          </div>
          {external.length === 0 ? (
            <div className="cc-alt-empty">No suggestions available</div>
          ) : (
            external.map((s: any, i: number) => (
              <div key={i} className="cc-ext-item">
                <div className="cc-ext-item-top">
                  <span className="cc-ext-name">{s.name}</span>
                  <div style={{ display: 'flex', gap: 4, flexShrink: 0 }}>
                    <button
                      className="cc-btn cc-btn--ghost"
                      style={{ padding: '3px 8px' }}
                      onClick={() => onAction({ type: 'send', text: `Analyze ${s.name}` })}
                    >
                      Analyze
                    </button>
                    {s.website && (
                      <a
                        href={s.website}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="cc-btn cc-btn--outline"
                        style={{ padding: '3px 8px', textDecoration: 'none' }}
                      >
                        <ExternalLink size={11} />
                      </a>
                    )}
                  </div>
                </div>
                <div className="cc-ext-rationale">{s.rationale}</div>
              </div>
            ))
          )}
        </div>

        {/* Compare CTA — only when there are internal alternatives */}
        {!notInPortfolio && (internal.length + external.length) >= 2 && target && (
          <div className="cc-alt-section" style={{ borderTop: '1px solid var(--color-border)' }}>
            <button
              className="cc-btn cc-btn--primary"
              style={{ width: '100%', justifyContent: 'center' }}
              onClick={() => navigate(data.compareUrl || `/compare?ids=${target.id}`)}
            >
              <Scale size={13} /> Open Full Comparison
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Comparison Table ─────────────────────────────────────────────────────────

function ComparisonTable({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  const suppliers: any[] = data.suppliers || [];
  const rows: any[] = data.dimensionComparison || [];

  if (suppliers.length < 2) return null;

  return (
    <div className="cc-wrap">
      <div className="cc-compare-wrap">
        <div className="cc-compare-header">
          <div className="cc-compare-title">Side-by-Side Comparison</div>
          <RiskBadge
            label={suppliers.reduce((a, b) =>
              a.overallScore < b.overallScore ? a : b
            ).overallLabel}
          />
        </div>

        {/* Overall row */}
        <div className="cc-compare-table-wrap">
          <table className="cc-compare-table">
            <thead>
              <tr>
                <th>Dimension</th>
                {suppliers.map((s: any) => (
                  <th key={s.id}>{s.parentName || s.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {/* Overall score row */}
              <tr>
                <td className="cc-compare-dim">overall</td>
                {suppliers.map((s: any) => {
                  const label = s.overallLabel || scoreLabel(s.overallScore);
                  return (
                    <td key={s.id}>
                      <div className="cc-compare-cell">
                        <span
                          className="cc-compare-cell-score"
                          style={{ color: riskColor(label) }}
                        >
                          {s.overallScore?.toFixed(1)}%
                        </span>
                        <RiskBadge label={label} />
                      </div>
                    </td>
                  );
                })}
              </tr>
              {rows.map((row: any) => (
                <tr key={row.dimension}>
                  <td className="cc-compare-dim">{row.dimension}</td>
                  {suppliers.map((s: any) => {
                    const cell = row.suppliers?.[s.name] || row.suppliers?.[s.parentName] || {};
                    const label = scoreLabel(cell.score || 0);
                    return (
                      <td key={s.id}>
                        <div className="cc-compare-cell">
                          <span
                            className="cc-compare-cell-score"
                            style={{ color: riskColor(label) }}
                          >
                            {cell.score?.toFixed(0) ?? '—'}%
                          </span>
                          <TrendIcon trend={cell.trend} />
                        </div>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="cc-compare-footer">
          <span className="cc-compare-rec">{data.recommendation}</span>
          {data.compareUrl && (
            <button
              className="cc-btn cc-btn--primary"
              onClick={() => navigate(data.compareUrl)}
            >
              <Scale size={12} /> Full Compare
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Portfolio Stats ──────────────────────────────────────────────────────────

function PortfolioStats({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  const dist = data.riskDistribution || {};
  const highCrit = (dist.high || 0) + (dist.critical || 0);

  return (
    <div className="cc-wrap">
      <div className="cc-stats">
        <div className="cc-stat-chip">
          <div className="cc-stat-chip-val">{data.totalSuppliers}</div>
          <div className="cc-stat-chip-label">Total suppliers</div>
        </div>
        <div className="cc-stat-chip">
          <div
            className={`cc-stat-chip-val ${
              data.portfolioHealthScore > 65 ? 'cc-stat-chip-val--good' :
              data.portfolioHealthScore > 40 ? 'cc-stat-chip-val--warning' : 'cc-stat-chip-val--danger'
            }`}
          >
            {data.portfolioHealthScore?.toFixed(0)}%
          </div>
          <div className="cc-stat-chip-label">Health score</div>
        </div>
        <div className="cc-stat-chip">
          <div className={`cc-stat-chip-val ${highCrit > 5 ? 'cc-stat-chip-val--danger' : 'cc-stat-chip-val--warning'}`}>
            {highCrit}
          </div>
          <div className="cc-stat-chip-label">High/Critical risk</div>
        </div>
        <div className="cc-stat-chip">
          <div className={`cc-stat-chip-val ${data.criticalSignals > 0 ? 'cc-stat-chip-val--danger' : ''}`}>
            {data.totalActiveSignals}
          </div>
          <div className="cc-stat-chip-label">Active signals</div>
        </div>
      </div>
      {data.topAtRisk && data.topAtRisk.length > 0 && (
        <div style={{ marginTop: 8 }}>
          <button
            className="cc-btn cc-btn--ghost"
            style={{ width: '100%', justifyContent: 'center' }}
            onClick={() => navigate('/suppliers?sort=risk')}
          >
            <Eye size={12} /> View Top At-Risk Suppliers
          </button>
        </div>
      )}
    </div>
  );
}

// ─── Watchlist Confirmation ───────────────────────────────────────────────────

function WatchlistConfirmation({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const navigate = useNavigate();
  if (!data.success) return null;
  const report = data.report || {};

  return (
    <div className="cc-wrap">
      <div className="cc-watchlist-confirm">
        <div className="cc-watchlist-icon">
          <CheckCircle size={16} />
        </div>
        <div className="cc-watchlist-text">
          <div className="cc-watchlist-title">
            {report.parentName || report.name || 'Company'} added to watchlist
          </div>
          <div className="cc-watchlist-sub">{data.message}</div>
          <div className="cc-watchlist-actions">
            <button
              className="cc-btn cc-btn--success"
              onClick={() => navigate(`/suppliers/${data.supplierId}`)}
            >
              <Eye size={12} /> View Profile
            </button>
            <button
              className="cc-btn cc-btn--outline"
              onClick={() => onAction({
                type: 'send',
                text: `Compare ${report.parentName || report.name} with similar suppliers`,
              })}
            >
              <Scale size={12} /> Compare
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Dimension Detail ─────────────────────────────────────────────────────────

function DimensionDetail({ data, onAction }: { data: any; onAction: ChatActionHandler }) {
  const label = scoreLabel(data.score || 0);
  return (
    <div className="cc-wrap">
      <div className="cc-dim-detail">
        <div className="cc-dim-detail-header">
          <div className="cc-dim-detail-title">
            {data.dimension} risk — {data.supplierName}
          </div>
          <RiskBadge label={label} />
        </div>
        <div className="cc-dim-detail-body">
          <ScoreBar score={data.score} label={label} />
          <div style={{ fontSize: '0.72rem', color: 'var(--color-text-secondary)' }}>
            Score: <strong>{data.score?.toFixed(1)}%</strong> · Confidence: {data.confidence?.toFixed(0)}%
            {data.trend && <> · Trend: <TrendIcon trend={data.trend} /></>}
          </div>
          {data.topFactors?.length > 0 && (
            <div className="cc-dim-detail-factors">
              {data.topFactors.map((f: string, i: number) => (
                <div key={i} className="cc-dim-detail-factor">{f}</div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ─── Main dispatcher ──────────────────────────────────────────────────────────

export const ChatComponent: React.FC<Props> = ({ kind, payload, onAction }) => {
  switch (kind) {
    case 'supplier_profile_card': return <SupplierProfileCard data={payload} onAction={onAction} />;
    case 'supplier_cards':        return <SupplierCards data={payload} onAction={onAction} />;
    case 'alternatives_panel':    return <AlternativesPanel data={payload} onAction={onAction} />;
    case 'comparison_table':      return <ComparisonTable data={payload} onAction={onAction} />;
    case 'portfolio_stats':       return <PortfolioStats data={payload} onAction={onAction} />;
    case 'watchlist_confirmation': return <WatchlistConfirmation data={payload} onAction={onAction} />;
    case 'dimension_detail':      return <DimensionDetail data={payload} onAction={onAction} />;
    default: return null;
  }
};
