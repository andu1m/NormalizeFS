import React from 'react';
import { Search } from 'lucide-react';
import { FilterChips } from '../common/FilterChips';
import './SignalFilters.css';

interface SignalFiltersProps {
  search: string;
  setSearch: (v: string) => void;
  selectedCategories: string[];
  setSelectedCategories: (v: string[]) => void;
  selectedSeverities: string[];
  setSelectedSeverities: (v: string[]) => void;
  selectedEpistemics: string[];
  setSelectedEpistemics: (v: string[]) => void;
}

export const SignalFilters: React.FC<SignalFiltersProps> = ({
  search, setSearch,
  selectedCategories, setSelectedCategories,
  selectedSeverities, setSelectedSeverities,
  selectedEpistemics, setSelectedEpistemics
}) => {
  const categories = ['financial', 'operational', 'reputational', 'compliance', 'geopolitical', 'cyber'];
  const severities = ['critical', 'high', 'medium', 'low'];
  const epistemics = ['fact', 'opinion', 'inference'];

  return (
    <div className="sig-filters">
      <div className="search-container full">
        <Search size={18} className="search-icon" />
        <input 
          type="text" 
          placeholder="Search signals by title, summary, or supplier..." 
          className="search-input full"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="sig-filter-rows">
        <div className="filter-group">
          <span className="filter-label">Category:</span>
          <FilterChips options={categories} selected={selectedCategories} onChange={setSelectedCategories} />
        </div>
        <div className="filter-group">
          <span className="filter-label">Severity:</span>
          <FilterChips options={severities} selected={selectedSeverities} onChange={setSelectedSeverities} />
        </div>
        <div className="filter-group">
          <span className="filter-label">Epistemic:</span>
          <FilterChips options={epistemics} selected={selectedEpistemics} onChange={setSelectedEpistemics} />
        </div>
      </div>
    </div>
  );
};
