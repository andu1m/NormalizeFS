import React, { useState, useMemo, useEffect } from 'react';
import { fetchAllSignals, fetchSuppliers } from '../data/api';
import { SignalCard } from '../components/signals/SignalCard';
import { SignalFilters } from '../components/signals/SignalFilters';
import { EmptyState } from '../components/common/EmptyState';
import { Signal, Supplier } from '../types';
import { Loader } from 'lucide-react';

export const Signals: React.FC = () => {
  const [allSignals, setAllSignals] = useState<Signal[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [selectedSeverities, setSelectedSeverities] = useState<string[]>([]);
  const [selectedEpistemics, setSelectedEpistemics] = useState<string[]>([]);

  useEffect(() => {
    let mounted = true;
    Promise.all([fetchAllSignals(), fetchSuppliers()]).then(([sigs, sups]) => {
      if (!mounted) return;
      setAllSignals(sigs);
      setSuppliers(sups);
      setLoading(false);
    }).catch(err => {
      if (!mounted) return;
      console.error('Error fetching signals:', err);
      setLoading(false);
    });
    return () => { mounted = false; };
  }, []);

  // Build a supplier name lookup map for display
  const supplierNameMap = useMemo(() => {
    const map: Record<string, string> = {};
    suppliers.forEach(s => { map[s.id] = s.name; });
    return map;
  }, [suppliers]);

  const filteredSignals = useMemo(() => {
    return allSignals.filter(s => {
      if (search) {
        const textToSearch = `${s.title} ${s.summary} ${supplierNameMap[s.supplierId] || ''}`.toLowerCase();
        if (!textToSearch.includes(search.toLowerCase())) return false;
      }

      if (selectedCategories.length > 0 && !selectedCategories.includes(s.category)) return false;
      if (selectedSeverities.length > 0 && !selectedSeverities.includes(s.severity)) return false;
      if (selectedEpistemics.length > 0 && !selectedEpistemics.includes(s.epistemic)) return false;

      return true;
    }).sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime());
  }, [allSignals, search, selectedCategories, selectedSeverities, selectedEpistemics, supplierNameMap]);

  if (loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--color-text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
        <Loader className="spin" size={24} />
        <span>Loading signals from pipeline...</span>
      </div>
    );
  }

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
            <SignalCard key={signal.id} signal={signal} supplierName={supplierNameMap[signal.supplierId]} />
          ))
        )}
      </div>
    </div>
  );
};
