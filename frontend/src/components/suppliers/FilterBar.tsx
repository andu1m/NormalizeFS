import React from 'react';
import { Search, Grid, List } from 'lucide-react';
import { FilterChips } from '../common/FilterChips';
import './FilterBar.css';

interface FilterBarProps {
  search: string;
  setSearch: (v: string) => void;
  selectedCountries: string[];
  setSelectedCountries: (v: string[]) => void;
  selectedRisks: string[];
  setSelectedRisks: (v: string[]) => void;
  viewMode: 'grid' | 'table';
  setViewMode: (v: 'grid' | 'table') => void;
  sortOption: string;
  setSortOption: (v: string) => void;
  countries: string[];
}

export const FilterBar: React.FC<FilterBarProps> = ({
  search, setSearch,
  selectedCountries, setSelectedCountries,
  selectedRisks, setSelectedRisks,
  viewMode, setViewMode,
  sortOption, setSortOption,
  countries
}) => {
  const riskOptions = ['low', 'medium', 'high', 'critical'];

  return (
    <div className="filter-bar">
      <div className="filter-row top-row">
        <div className="search-container full">
          <Search size={18} className="search-icon" />
          <input 
            type="text" 
            placeholder="Search suppliers by name, parent, or ID..." 
            className="search-input full"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="view-toggles">
          <button className={`view-btn ${viewMode === 'grid' ? 'active' : ''}`} onClick={() => setViewMode('grid')}>
            <Grid size={18} />
          </button>
          <button className={`view-btn ${viewMode === 'table' ? 'active' : ''}`} onClick={() => setViewMode('table')}>
            <List size={18} />
          </button>
        </div>
      </div>

      <div className="filter-row bottom-row">
        <div className="filter-group">
          <span className="filter-label">Risk Level:</span>
          <FilterChips 
            options={riskOptions} 
            selected={selectedRisks} 
            onChange={setSelectedRisks} 
          />
        </div>

        <div className="filter-group">
          <span className="filter-label">Country:</span>
          <FilterChips 
            options={countries} 
            selected={selectedCountries} 
            onChange={setSelectedCountries} 
          />
        </div>

        <div className="filter-group sort-group">
          <span className="filter-label">Sort By:</span>
          <select 
            value={sortOption} 
            onChange={e => setSortOption(e.target.value)}
            className="sort-select"
          >
            <option value="name">Name (A-Z)</option>
            <option value="risk-desc">Risk (High to Low)</option>
            <option value="risk-asc">Risk (Low to High)</option>
            <option value="country">Country</option>
          </select>
        </div>
      </div>
    </div>
  );
};
