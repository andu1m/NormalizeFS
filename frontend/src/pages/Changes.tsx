import React, { useState } from 'react';
import { mockChanges } from '../data/changes';
import { ChangeCard } from '../components/changes/ChangeCard';
import { ChangeTimeline } from '../components/changes/ChangeTimeline';
import { List, GitCommit } from 'lucide-react';
import './Changes.css';

export const Changes: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'new' | 'changed' | 'resolved'>('changed');
  const [viewMode, setViewMode] = useState<'list' | 'timeline'>('list');

  const newCount = mockChanges.filter(c => c.type === 'new').length;
  const changedCount = mockChanges.filter(c => c.type === 'changed').length;
  const resolvedCount = mockChanges.filter(c => c.type === 'resolved').length;

  const filtered = mockChanges.filter(c => c.type === activeTab)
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
              {filtered.map(c => <ChangeCard key={c.id} change={c} />)}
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
