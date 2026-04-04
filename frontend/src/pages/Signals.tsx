import React, { useState, useMemo } from 'react';
import { mockSignals } from '../data/signals';
import { getSupplierById } from '../data/suppliers';
import { SignalCard } from '../components/signals/SignalCard';
import { SignalFilters } from '../components/signals/SignalFilters';
import { EmptyState } from '../components/common/EmptyState';

export const Signals: React.FC = () => {
  const [search, setSearch] = useState('');
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedSeverities, setSelectedSeverities] = useState<string[]>([]);
  const [selectedEpistemics, setSelectedEpistemics] = useState<string[]>([]);

  const filteredSignals = useMemo(() => {
    return mockSignals.filter(s => {
      // search
      if (search) {
        const textToSearch = `${s.title} ${s.summary} ${getSupplierById(s.supplierId)?.name || ''}`.toLowerCase();
        if (!textToSearch.includes(search.toLowerCase())) return false;
      }
      
      if (selectedCategories.length > 0 && !selectedCategories.includes(s.category)) return false;
      if (selectedSeverities.length > 0 && !selectedSeverities.includes(s.severity)) return false;
      if (selectedEpistemics.length > 0 && !selectedEpistemics.includes(s.epistemic)) return false;

      return true;
    }).sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
  }, [search, selectedCategories, selectedSeverities, selectedEpistemics]);

  return (
    <div style={{ paddingBottom: '40px' }}>
      <SignalFilters 
        search={search} setSearch={setSearch}
        selectedCategories={selectedCategories} setSelectedCategories={setSelectedCategories}
        selectedSeverities={selectedSeverities} setSelectedSeverities={setSelectedSeverities}
        selectedEpistemics={selectedEpistemics} setSelectedEpistemics={setSelectedEpistemics}
      />

      <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
        {filteredSignals.length === 0 ? (
          <EmptyState title="No signals found" description="Adjust your filters to see more results." />
        ) : (
          filteredSignals.map(signal => (
            <SignalCard key={signal.id} signal={signal} />
          ))
        )}
      </div>
    </div>
  );
};
