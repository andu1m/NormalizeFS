import React, { useState, useEffect, useMemo } from 'react';
import { fetchSuppliers, analyzeCompany } from '../../data/api';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import './compare.css';

function getRiskVariant(label: string): 'success' | 'warning' | 'danger' | 'critical' {
  switch (label) {
    case 'critical': return 'critical';
    case 'high': return 'danger';
    case 'medium': return 'warning';
    default: return 'success';
  }
}

interface CompareSupplierSearchProps {
  existingIds: string[];
  onSelectExisting: (supplier: Supplier) => void;
  onAnalyzeNew: (name: string, country?: string) => void;
  onClose: () => void;
}

export const CompareSupplierSearch: React.FC<CompareSupplierSearchProps> = ({
  existingIds, onSelectExisting, onAnalyzeNew, onClose,
}) => {
  const [tab, setTab] = useState<'portfolio' | 'analyze'>('portfolio');
  const [allSuppliers, setAllSuppliers] = useState<Supplier[]>([]);
  const [search, setSearch] = useState('');
  const [analyzeName, setAnalyzeName] = useState('');
  const [analyzeCountry, setAnalyzeCountry] = useState('');
  const [analyzing, setAnalyzing] = useState(false);

  useEffect(() => {
    fetchSuppliers().then(data => setAllSuppliers(data || [])).catch(() => {});
  }, []);

  const filtered = useMemo(() => {
    return allSuppliers
      .filter(s => !existingIds.includes(s.id))
      .filter(s => {
        if (!search) return true;
        const text = `${s.name} ${s.parentName} ${s.countryName}`.toLowerCase();
        return text.includes(search.toLowerCase());
      })
      .slice(0, 30);
  }, [allSuppliers, existingIds, search]);

  const handleAnalyze = async () => {
    if (!analyzeName.trim()) return;
    setAnalyzing(true);
    onAnalyzeNew(analyzeName.trim(), analyzeCountry.trim() || undefined);
    onClose();
  };

  return (
    <>
      <div className="compare-search-overlay" onClick={onClose} />
      <div className="compare-search-popover">
        <div className="compare-search-tabs">
          <button
            className={`compare-search-tab ${tab === 'portfolio' ? 'compare-search-tab--active' : ''}`}
            onClick={() => setTab('portfolio')}
          >
            Portfolio
          </button>
          <button
            className={`compare-search-tab ${tab === 'analyze' ? 'compare-search-tab--active' : ''}`}
            onClick={() => setTab('analyze')}
          >
            Analyze New
          </button>
        </div>

        <div className="compare-search-body">
          {tab === 'portfolio' ? (
            <>
              <input
                className="compare-search-input"
                type="text"
                placeholder="Search suppliers..."
                value={search}
                onChange={e => setSearch(e.target.value)}
                autoFocus
              />
              <div className="compare-search-list">
                {filtered.length === 0 ? (
                  <div className="compare-search-empty">
                    {search ? 'No matching suppliers' : 'No suppliers available'}
                  </div>
                ) : (
                  filtered.map(sup => (
                    <div
                      key={sup.id}
                      className="compare-search-item"
                      onClick={() => { onSelectExisting(sup); onClose(); }}
                    >
                      <div>
                        <div className="compare-search-item-name">{sup.name}</div>
                        <div className="compare-search-item-meta">{sup.countryName || sup.country}</div>
                      </div>
                      <Badge
                        label={sup.riskProfile.overallLabel}
                        variant={getRiskVariant(sup.riskProfile.overallLabel)}
                      />
                    </div>
                  ))
                )}
              </div>
            </>
          ) : (
            <div className="compare-search-analyze-form">
              <input
                className="compare-search-input"
                type="text"
                placeholder="Company name"
                value={analyzeName}
                onChange={e => setAnalyzeName(e.target.value)}
                autoFocus
              />
              <input
                className="compare-search-input"
                type="text"
                placeholder="Country code (optional, e.g. US)"
                value={analyzeCountry}
                onChange={e => setAnalyzeCountry(e.target.value)}
              />
              <button
                className="compare-search-analyze-btn"
                onClick={handleAnalyze}
                disabled={!analyzeName.trim() || analyzing}
              >
                {analyzing ? 'Analyzing...' : 'Analyze & Compare'}
              </button>
            </div>
          )}
        </div>
      </div>
    </>
  );
};
