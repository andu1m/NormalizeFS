import React, { useState, useMemo } from 'react';
import { useLocation } from 'react-router-dom';
import { mockSuppliers } from '../data/suppliers';
import { SupplierCard } from '../components/suppliers/SupplierCard';
import { SupplierRow } from '../components/suppliers/SupplierRow';
import { FilterBar } from '../components/suppliers/FilterBar';
import { EmptyState } from '../components/common/EmptyState';

export const Suppliers: React.FC = () => {
  const location = useLocation();
  const searchParams = new URLSearchParams(location.search);
  const initialRisk = searchParams.get('risk');
  const initialSort = searchParams.get('sort');

  const [search, setSearch] = useState('');
  const [selectedCountries, setSelectedCountries] = useState<string[]>([]);
  const [selectedRisks, setSelectedRisks] = useState<string[]>(initialRisk ? [initialRisk] : []);
  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');
  const [sortOption, setSortOption] = useState(initialSort === 'risk' ? 'risk-desc' : 'name');

  const uniqueCountries = useMemo(() => {
    const list = mockSuppliers.map(s => s.country);
    return Array.from(new Set(list)).sort();
  }, []);

  const filteredAndSorted = useMemo(() => {
    let filtered = mockSuppliers.filter(s => {
      // Search
      const textScope = `${s.name} ${s.parentName} ${s.id}`.toLowerCase();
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
  }, [search, selectedCountries, selectedRisks, sortOption]);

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
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: '24px' }}>
            {filteredAndSorted.map(sup => (
              <SupplierCard key={sup.id} supplier={sup} />
            ))}
          </div>
        ) : (
          <div style={{ backgroundColor: 'var(--color-card)', border: '1px solid var(--color-border)', borderRadius: '12px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
              <thead>
                <tr style={{ backgroundColor: 'var(--color-bg)', borderBottom: '1px solid var(--color-border)' }}>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Supplier</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Location</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Score</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Risk Level</th>
                  <th style={{ padding: '16px', color: 'var(--color-text-secondary)', fontWeight: 600 }}>Data Confidence</th>
                </tr>
              </thead>
              <tbody>
                {filteredAndSorted.map(sup => (
                  <SupplierRow key={sup.id} supplier={sup} />
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
    </div>
  );
};
