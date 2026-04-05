import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useLocation } from 'react-router-dom';
import { Scale } from 'lucide-react';
import { fetchSupplierById, analyzeCompany } from '../data/api';
import { Supplier } from '../types';
import { CompareRadarChart } from '../components/compare/CompareRadarChart';
import { CompareSlotCard } from '../components/compare/CompareSlotCard';
import { CompareSupplierSearch } from '../components/compare/CompareSupplierSearch';
import { CompareMetadataRow } from '../components/compare/CompareMetadataRow';
import { CompareDimensionTable } from '../components/compare/CompareDimensionTable';
import { CompareSignalSummary } from '../components/compare/CompareSignalSummary';
import { CompareChangeSummary } from '../components/compare/CompareChangeSummary';
import './Compare.css';

interface CompareSlot {
  id: string;
  supplier: Supplier | null;
  loading: boolean;
  error: string | null;
  source: 'persisted' | 'adhoc';
}

let slotCounter = 0;
function nextSlotId(): string {
  return `slot-${++slotCounter}`;
}

export const Compare: React.FC = () => {
  const location = useLocation();
  const [slots, setSlots] = useState<CompareSlot[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);
  const searchAnchorRef = useRef<HTMLDivElement>(null);
  const initializedRef = useRef(false);

  // Read IDs from URL on mount
  useEffect(() => {
    if (initializedRef.current) return;
    initializedRef.current = true;

    const params = new URLSearchParams(location.search);
    const idsParam = params.get('ids');
    if (!idsParam) return;

    const ids = idsParam.split(',').filter(Boolean);
    ids.forEach(id => {
      const slotId = nextSlotId();
      setSlots(prev => [...prev, { id: slotId, supplier: null, loading: true, error: null, source: 'persisted' }]);

      fetchSupplierById(id).then(sup => {
        setSlots(prev => prev.map(s =>
          s.id === slotId
            ? { ...s, supplier: sup || null, loading: false, error: sup ? null : 'Supplier not found' }
            : s
        ));
      }).catch(() => {
        setSlots(prev => prev.map(s =>
          s.id === slotId ? { ...s, loading: false, error: 'Failed to load' } : s
        ));
      });
    });
  }, [location.search]);

  // Sync persisted IDs to URL
  const syncUrl = useCallback((currentSlots: CompareSlot[]) => {
    const persistedIds = currentSlots
      .filter(s => s.source === 'persisted' && s.supplier)
      .map(s => s.supplier!.id);
    const params = persistedIds.length > 0 ? `?ids=${persistedIds.join(',')}` : '';
    const newUrl = `${window.location.pathname}${params}`;
    window.history.replaceState(null, '', newUrl);
  }, []);

  const handleAddExisting = useCallback((supplier: Supplier) => {
    setSlots(prev => {
      // Prevent duplicates
      if (prev.some(s => s.supplier?.id === supplier.id)) return prev;
      const next = [...prev, {
        id: nextSlotId(),
        supplier,
        loading: false,
        error: null,
        source: 'persisted' as const,
      }];
      syncUrl(next);
      return next;
    });
  }, [syncUrl]);

  const handleAnalyzeNew = useCallback((name: string, country?: string) => {
    const slotId = nextSlotId();
    setSlots(prev => [...prev, { id: slotId, supplier: null, loading: true, error: null, source: 'adhoc' }]);

    analyzeCompany(name, country).then(sup => {
      setSlots(prev => prev.map(s =>
        s.id === slotId ? { ...s, supplier: sup, loading: false } : s
      ));
    }).catch(err => {
      setSlots(prev => prev.map(s =>
        s.id === slotId ? { ...s, loading: false, error: err.message || 'Analysis failed' } : s
      ));
    });
  }, []);

  const handleRemove = useCallback((slotId: string) => {
    setSlots(prev => {
      const next = prev.filter(s => s.id !== slotId);
      syncUrl(next);
      return next;
    });
  }, [syncUrl]);

  const loadedSuppliers = slots
    .filter(s => s.supplier !== null)
    .map(s => s.supplier!);

  const existingIds = slots
    .filter(s => s.supplier)
    .map(s => s.supplier!.id);

  const showChart = loadedSuppliers.length >= 1;
  const showComparison = loadedSuppliers.length >= 2;

  return (
    <div className="compare-container">
      {/* Slot Bar */}
      <div className="compare-slot-bar">
        {slots.map((slot, index) => (
          <CompareSlotCard
            key={slot.id}
            supplier={slot.supplier}
            loading={slot.loading}
            error={slot.error}
            slotIndex={index}
            onRemove={() => handleRemove(slot.id)}
          />
        ))}
        {slots.length < 6 && (
          <div ref={searchAnchorRef} style={{ position: 'relative' }}>
            <CompareSlotCard
              slotIndex={slots.length}
              onClickEmpty={() => setSearchOpen(true)}
            />
            {searchOpen && (
              <CompareSupplierSearch
                existingIds={existingIds}
                onSelectExisting={handleAddExisting}
                onAnalyzeNew={handleAnalyzeNew}
                onClose={() => setSearchOpen(false)}
              />
            )}
          </div>
        )}
      </div>

      {/* Warning for 5+ suppliers */}
      {slots.filter(s => s.supplier).length > 4 && (
        <div style={{
          padding: '10px 16px',
          borderRadius: '8px',
          backgroundColor: 'rgba(217, 119, 6, 0.1)',
          color: 'var(--color-warning)',
          fontSize: '13px',
        }}>
          The radar chart works best with 4 or fewer suppliers. Visual overlap may reduce readability.
        </div>
      )}

      {/* Empty State */}
      {slots.length === 0 && (
        <div className="compare-empty-state">
          <Scale size={48} />
          <h3>Supplier Compare</h3>
          <p>
            Add two or more suppliers to compare their risk profiles side by side.
            Select from your portfolio or analyze a new company.
          </p>
        </div>
      )}

      {/* Radar + Metadata */}
      {showChart && (
        <div className={showComparison ? 'compare-body' : ''}>
          <div className="compare-card">
            <CompareRadarChart suppliers={loadedSuppliers} />
          </div>
          {showComparison && (
            <div className="compare-section">
              <h3 className="compare-section-title">Company Overview</h3>
              <CompareMetadataRow suppliers={loadedSuppliers} />
            </div>
          )}
        </div>
      )}

      {/* Dimension Table */}
      {showComparison && (
        <div className="compare-section">
          <h3 className="compare-section-title">Risk Dimensions</h3>
          <p className="compare-section-subtitle">Score, confidence, and trend for each risk dimension.</p>
          <div className="compare-card">
            <CompareDimensionTable suppliers={loadedSuppliers} />
          </div>
        </div>
      )}

      {/* Signal Summary */}
      {showComparison && (
        <div className="compare-section">
          <h3 className="compare-section-title">Signal Overview</h3>
          <p className="compare-section-subtitle">Distribution of signals by severity.</p>
          <CompareSignalSummary suppliers={loadedSuppliers} />
        </div>
      )}

      {/* Change Summary */}
      {showComparison && (
        <div className="compare-section">
          <h3 className="compare-section-title">Recent Changes</h3>
          <p className="compare-section-subtitle">Change events detected since last assessment.</p>
          <CompareChangeSummary suppliers={loadedSuppliers} />
        </div>
      )}
    </div>
  );
};
