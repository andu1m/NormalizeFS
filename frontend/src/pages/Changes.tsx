import React, { useState, useEffect } from 'react';
import { fetchAllChanges, fetchSuppliers } from '../data/api';
import { ChangeCard } from '../components/changes/ChangeCard';
import { ChangeTimeline } from '../components/changes/ChangeTimeline';
import { List, GitCommit, Loader } from 'lucide-react';
import { ChangeEvent, Supplier } from '../types';
import './Changes.css';

export const Changes: React.FC = () => {
  const [allChanges, setAllChanges] = useState<ChangeEvent[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [loading, setLoading] = useState(true);

  const [activeTab, setActiveTab] = useState<'new' | 'changed' | 'resolved'>('changed');
  const [viewMode, setViewMode] = useState<'list' | 'timeline'>('list');

  useEffect(() => {
    let mounted = true;
    Promise.all([fetchAllChanges(), fetchSuppliers()]).then(([changes, sups]) => {
      if (!mounted) return;
      setAllChanges(changes);
      setSuppliers(sups);
      setLoading(false);
    }).catch(err => {
      if (!mounted) return;
      console.error('Error fetching changes:', err);
      setLoading(false);
    });
    return () => { mounted = false; };
  }, []);

  // Build a supplier name lookup map
  const supplierNameMap: Record<string, string> = {};
  suppliers.forEach(s => { supplierNameMap[s.id] = s.name; });

  if (loading) {
    return (
      <div style={{ padding: '40px', textAlign: 'center', color: 'var(--color-text-secondary)', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px' }}>
        <Loader className="spin" size={24} />
        <span>Loading change events...</span>
      </div>
    );
  }

  const newCount = allChanges.filter(c => c.type === 'new').length;
  const changedCount = allChanges.filter(c => c.type === 'changed').length;
  const resolvedCount = allChanges.filter(c => c.type === 'resolved').length;

  const filtered = allChanges.filter(c => c.type === activeTab)
    .sort((a, b) => new Date(b.detectedAt).getTime() - new Date(a.detectedAt).getTime());

  return (
    <div className="changes-page-container">
      <div className="cp-summary-bar">
        <div style={{ flex: 1 }}>
          <span className="cp-summary-text">
            Detected <span className="cp-highlight highlight-danger" onClick={() => setActiveTab('new')}>{newCount} new risks</span>, 
            <span className="cp-highlight highlight-warning" onClick={() => setActiveTab('changed')}> {changedCount} changes</span>, and 
            <span className="cp-highlight highlight-success" onClick={() => setActiveTab('resolved')}> {resolvedCount} resolved issues</span> since the last assessment.
          </span>
        </div>

        <div className="cp-view-toggles">
          <button className={`cp-view-btn ${viewMode === 'list' ? 'active' : ''}`} onClick={() => setViewMode('list')}>
            <List size={18} />
          </button>
          <button className={`cp-view-btn ${viewMode === 'timeline' ? 'active' : ''}`} onClick={() => setViewMode('timeline')}>
            <GitCommit size={18} />
          </button>
        </div>
      </div>

      <div className="cp-tabs">
        <button className={`cp-tab ${activeTab === 'new' ? 'active' : ''}`} onClick={() => setActiveTab('new')}>New Risks</button>
        <button className={`cp-tab ${activeTab === 'changed' ? 'active' : ''}`} onClick={() => setActiveTab('changed')}>Changed</button>
        <button className={`cp-tab ${activeTab === 'resolved' ? 'active' : ''}`} onClick={() => setActiveTab('resolved')}>Resolved</button>
      </div>

      <div className="cp-content">
        {filtered.length === 0 ? (
          <div className="cp-empty">No changes found for this category.</div>
        ) : (
          viewMode === 'list' ? (
            <div className="cp-grid">
              {filtered.map(c => <ChangeCard key={c.id} change={c} supplierName={supplierNameMap[c.supplierId]} />)}
            </div>
          ) : (
            <div className="cp-timeline-wrapper">
              <ChangeTimeline changes={filtered} />
            </div>
          )
        )}
      </div>
    </div>
  );
};
