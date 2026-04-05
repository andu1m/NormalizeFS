import React, { useState } from 'react';
import { Signal, FilteredArticle } from '../../types';
import { Badge } from '../common/Badge';
import { FilterChips } from '../common/FilterChips';
import { Globe, FileText, Rss, MessageCircle, AlertCircle, ExternalLink, ChevronDown, ChevronRight } from 'lucide-react';
import './SignalTimeline.css';

interface SignalTimelineProps {
  signals: Signal[];
  filteredArticles?: FilteredArticle[];
}

export const SignalTimeline: React.FC<SignalTimelineProps> = ({ signals, filteredArticles = [] }) => {
  const [selectedSeverities, setSelectedSeverities] = useState<string[]>([]);
  const [selectedEpistemics, setSelectedEpistemics] = useState<string[]>([]);
  const [noiseExpanded, setNoiseExpanded] = useState(false);
  
  const severities = ['critical', 'high', 'medium', 'low'];
  const epistemics = ['fact', 'opinion', 'inference'];

  const filtered = signals.filter(s => {
    if (selectedSeverities.length > 0 && !selectedSeverities.includes(s.severity)) return false;
    if (selectedEpistemics.length > 0 && !selectedEpistemics.includes(s.epistemic)) return false;
    return true;
  });

  const getSourceIcon = (type: string) => {
    switch(type) {
      case 'official_filing': return <FileText size={16} />;
      case 'news_wire': return <Globe size={16} />;
      case 'blog': return <Rss size={16} />;
      case 'social_media': return <MessageCircle size={16} />;
      default: return <AlertCircle size={16} />;
    }
  };

  return (
    <div className="signal-timeline-container">
      <div className="st-filters">
        <FilterChips options={severities} selected={selectedSeverities} onChange={setSelectedSeverities} />
        <div className="st-filter-divider" />
        <FilterChips options={epistemics} selected={selectedEpistemics} onChange={setSelectedEpistemics} />
      </div>

      <div className="st-timeline">
        {filtered.length === 0 ? (
          <div className="st-empty">No signals match the current filters.</div>
        ) : (
          filtered.map((signal, index) => (
            <div key={signal.id} className="st-item">
              <div className="st-node"></div>
              {index !== filtered.length - 1 && <div className="st-line"></div>}
              
              <div className="st-content">
                <div className="st-header">
                  <span className="st-date">{new Date(signal.date).toLocaleDateString()}</span>
                  <div className="st-badges">
                    <Badge label={signal.severity} variant={signal.severity === 'critical' ? 'critical' : signal.severity === 'high' ? 'danger' : signal.severity === 'medium' ? 'warning' : 'success'} />
                    <Badge label={signal.epistemic} variant="neutral" />
                  </div>
                </div>
                
                {signal.url ? (
                  <a href={signal.url} target="_blank" rel="noopener noreferrer" className="st-title-link">
                    <h4 className="st-title">{signal.title}</h4>
                  </a>
                ) : (
                  <h4 className="st-title">{signal.title}</h4>
                )}
                <p className="st-summary">{signal.summary}</p>
                
                <div className="st-matters">
                  <strong>Why it matters:</strong> {signal.whyItMatters}
                </div>
                
                <div className="st-footer">
                  <div className="st-source">
                    {getSourceIcon(signal.sourceType)}
                    {signal.url ? (
                      <a href={signal.url} target="_blank" rel="noopener noreferrer" className="st-source-link">
                        {signal.source} <ExternalLink size={12} className="st-external-icon" />
                      </a>
                    ) : (
                      <span>{signal.source}</span>
                    )}
                  </div>
                  <div className="st-relevance">
                    Relevance: {Math.round(signal.relevanceScore * 100)}%
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {filteredArticles.length > 0 && (
        <div className="st-noise-section">
          <button className="st-noise-toggle" onClick={() => setNoiseExpanded(v => !v)}>
            {noiseExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            <span>{filteredArticles.length} article{filteredArticles.length !== 1 ? 's' : ''} filtered as noise</span>
          </button>
          {noiseExpanded && (
            <div className="st-noise-list">
              {filteredArticles.map((a, i) => (
                <div key={i} className="st-noise-item">
                  <div className="st-noise-title">
                    {a.url ? (
                      <a href={a.url} target="_blank" rel="noopener noreferrer">{a.title}</a>
                    ) : (
                      <span>{a.title}</span>
                    )}
                  </div>
                  <div className="st-noise-meta">
                    <span className="st-noise-source">{a.source}</span>
                    <span className="st-noise-reason">{a.filterReason}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
