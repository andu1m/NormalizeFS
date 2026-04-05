import React, { useState, useMemo, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { fetchSuppliers } from '../data/api';
import { SupplierCard } from '../components/suppliers/SupplierCard';
import { SupplierRow } from '../components/suppliers/SupplierRow';
import { FilterBar } from '../components/suppliers/FilterBar';
import { EmptyState } from '../components/common/EmptyState';
import { Supplier } from '../types';
import { Loader, Scale } from 'lucide-react';
import '../components/compare/compare.css';

const CATEGORY_LABELS: Record<string, string> = {
  'it_software': 'IT / Software',
  'security': 'Security Services',
  'logistics': 'Logistics & Supply Chain',
  'manufacturing': 'Manufacturing & Production',
  'chemicals': 'Chemicals & Raw Materials',
  'services': 'Professional Services',
  'hardware': 'Hardware & Equipment',
  'transportation': 'Transportation & Fleet',
  'packaging': 'Packaging Solutions'
};

const getCategoryLabel = (category?: string) => {
  if (!category) return 'Other / Uncategorized';
  const norm = category.toLowerCase().trim();
  if (CATEGORY_LABELS[norm]) return CATEGORY_LABELS[norm];
  return norm
    .split('_')
    .map(word => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
};

export const Suppliers: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const searchParams = new URLSearchParams(location.search);
  const initialRisk = searchParams.get('risk');
  const initialSort = searchParams.get('sort');

  const [suppliersData, setSuppliersData] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);
  const [compareSelection, setCompareSelection] = useState<string[]>([]);

  const [search, setSearch] = useState('');
  const [selectedCountries, setSelectedCountries] = useState<string[]>([]);
  const [selectedRisks, setSelectedRisks] = useState<string[]>(initialRisk ? [initialRisk] : []);
  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');
  const [sortOption, setSortOption] = useState(initialSort === 'risk' ? 'risk-desc' : 'name');

  const toggleCompareSelect = (id: string) => {
    setCompareSelection(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  useEffect(() => {
    let mounted = true;
    fetchSuppliers().then(data => {
      if (!mounted) return;
      setSuppliersData(data || []);
      setLoading(false);
    }).catch(err => {
      if (!mounted) return;
      console.error('Error fetching suppliers:', err);
      setSuppliersData([]);
      setLoading(false);
    });
    return () => { mounted = false; };
  }, []);

  const uniqueCountries = useMemo(() => {
    const list = suppliersData.map(s => s.country);
    return Array.from(new Set(list)).sort();
  }, [suppliersData]);

  const filteredAndSorted = useMemo(() => {
    let filtered = suppliersData.filter(s => {
      // Search
      const textScope = `${s.name} ${s.parentName} ${s.id} ${getCategoryLabel(s.category)}`.toLowerCase();
      if (search && !textScope.includes(search.toLowerCase())) return false;
      
      // Country
      if (selectedCountries.length > 0 && !selectedCountries.includes(s.country)) return false;

      // Risk
      if (selectedRisks.length > 0 && !selectedRisks.includes(s.riskProfile.overallLabel)) return false;

      return true;
    });

    // Sort
    filtered = filtered.sort((a, b) => {
      switch (sortOption) {
        case 'name':
          return a.name.localeCompare(b.name);
        case 'risk-desc':
          return b.riskProfile.overall - a.riskProfile.overall;
        case 'risk-asc':
          return a.riskProfile.overall - b.riskProfile.overall;
        case 'country':
          return a.country.localeCompare(b.country);
        default:
          return 0;
      }
    });

    return filtered;
  }, [suppliersData, search, selectedCountries, selectedRisks, sortOption]);

  const groupedSuppliers = useMemo(() => {
    const groups: Record<string, Supplier[]> = {};
    filteredAndSorted.forEach(sup => {
      const cat = sup.category || 'uncategorized';
      if (!groups[cat]) groups[cat] = [];
      groups[cat].push(sup);
    });

    // Sort categories alphabetically, put 'uncategorized' at the end
    const sortedKeys = Object.keys(groups).sort((a, b) => {
      if (a === 'uncategorized') return 1;
      if (b === 'uncategorized') return -1;
      return getCategoryLabel(a).localeCompare(getCategoryLabel(b));
    });

    return sortedKeys.map(key => ({
      key,
      label: getCategoryLabel(key),
      suppliers: groups[key]
    }));
  }, [filteredAndSorted]);

  if (loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--color-text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
        <Loader className="spin" size={24} />
        <span>Loading suppliers from pipeline...</span>
      </div>
    );
  }

  return (
    <div style={{ paddingBottom: '40px' }}>
      <FilterBar 
        search={search} setSearch={setSearch}
        selectedCountries={selectedCountries} setSelectedCountries={setSelectedCountries}
        selectedRisks={selectedRisks} setSelectedRisks={setSelectedRisks}
        viewMode={viewMode} setViewMode={setViewMode}
        sortOption={sortOption} setSortOption={setSortOption}
        countries={uniqueCountries}
      />

      {filteredAndSorted.length === 0 ? (
        <EmptyState 
          title="No suppliers found" 
          description="Try adjusting your filters or search terms." 
        />
      ) : (
        viewMode === 'grid' ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
            {groupedSuppliers.map(group => (
              <div key={group.key}>
                <h2 style={{ fontSize: '18px', fontWeight: 600, margin: '0 0 16px 0', borderBottom: '1px solid var(--color-border)', paddingBottom: '8px', color: 'var(--color-text-primary)' }}>
                  {group.label} <span style={{ color: 'var(--color-text-secondary)', fontSize: '14px', fontWeight: 400 }}>({group.suppliers.length})</span>
                </h2>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '24px' }}>
                  {group.suppliers.map(sup => (
                    <SupplierCard
                      key={sup.id}
                      supplier={sup}
                      selectable
                      selected={compareSelection.includes(sup.id)}
                      onToggleSelect={toggleCompareSelect}
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ backgroundColor: 'var(--color-card)', border: '1px solid var(--color-border)', borderRadius: '12px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr style={{ backgroundColor: 'var(--color-bg)', borderBottom: '1px solid var(--color-border)' }}>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600, width: '40px' }}></th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Supplier</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Location</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Score</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Risk Level</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Data Confidence</th>
                </tr>
              </thead>
              <tbody>
                {groupedSuppliers.map(group => (
                  <React.Fragment key={group.key}>
                    <tr style={{ backgroundColor: 'rgba(0,0,0,0.02)' }}>
                      <td colSpan={6} style={{ padding: '12px 16px', fontWeight: 600, color: 'var(--color-text-primary)' }}>
                        {group.label} ({group.suppliers.length})
                      </td>
                    </tr>
                    {group.suppliers.map(sup => (
                      <SupplierRow
                        key={sup.id}
                        supplier={sup}
                        selectable
                        selected={compareSelection.includes(sup.id)}
                        onToggleSelect={toggleCompareSelect}
                      />
                    ))}
                  </React.Fragment>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
      {/* Floating Compare Bar */}
      {compareSelection.length >= 2 && (
        <div className="compare-floating-bar">
          <Scale size={18} />
          <span className="compare-floating-bar-text">{compareSelection.length} suppliers selected</span>
          <button
            className="compare-floating-bar-btn"
            onClick={() => navigate(`/compare?ids=${compareSelection.join(',')}`)}
          >
            Compare
          </button>
          <button
            className="compare-floating-bar-clear"
            onClick={() => setCompareSelection([])}
          >
            Clear
          </button>
        </div>
      )}
    </div>
  );
};
