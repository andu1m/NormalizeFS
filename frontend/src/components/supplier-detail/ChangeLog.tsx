import React from 'react';
import { ChangeEvent } from '../../types';
import { Badge } from '../common/Badge';
import { PlusCircle, Edit3, CheckCircle } from 'lucide-react';
import './ChangeLog.css';

interface ChangeLogProps {
  changes: ChangeEvent[];
}

export const ChangeLog: React.FC<ChangeLogProps> = ({ changes }) => {
  if (changes.length === 0) {
    return (
      <div className="cl-empty">
        <CheckCircle size={32} color="var(--color-success)" />
        <p>No changes detected since last assessment.</p>
      </div>
    );
  }

  const columns = {
    new: changes.filter(c => c.type === 'new'),
    changed: changes.filter(c => c.type === 'changed'),
    resolved: changes.filter(c => c.type === 'resolved')
  };

  return (
    <div className="cl-container">
      <div className="cl-column">
        <h4 className="cl-col-title">
          <PlusCircle size={18} color="var(--color-danger)" /> 
          New Risks ({columns.new.length})
        </h4>
        <div className="cl-list">
          {columns.new.map(c => <ChangeItem key={c.id} change={c} />)}
        </div>
      </div>

      <div className="cl-column">
        <h4 className="cl-col-title">
          <Edit3 size={18} color="var(--color-warning)" /> 
          Changed ({columns.changed.length})
        </h4>
        <div className="cl-list">
          {columns.changed.map(c => <ChangeItem key={c.id} change={c} />)}
        </div>
      </div>

      <div className="cl-column">
        <h4 className="cl-col-title">
          <CheckCircle size={18} color="var(--color-success)" /> 
          Resolved ({columns.resolved.length})
        </h4>
        <div className="cl-list">
          {columns.resolved.map(c => <ChangeItem key={c.id} change={c} />)}
        </div>
      </div>
    </div>
  );
};

const ChangeItem: React.FC<{ change: ChangeEvent }> = ({ change }) => {
  return (
    <div className="cl-item">
      <div className="cl-item-header">
        <span className="cl-dim">{change.dimension}</span>
        <Badge label={change.severity} variant={change.severity === 'critical' ? 'critical' : change.severity === 'high' ? 'danger' : change.severity === 'medium' ? 'warning' : 'success'} />
      </div>
      
      {change.type === 'changed' && change.before && (
        <div className="cl-diff">
          <span className="cl-before">{change.before}</span>
          <span className="cl-arrow">&rarr;</span>
          <span className="cl-after">{change.after}</span>
        </div>
      )}
      {change.type !== 'changed' && (
        <div className="cl-diff">
          <span className="cl-after">{change.after}</span>
        </div>
      )}

      <p className="cl-explanation">{change.explanation}</p>
      <span className="cl-date">{new Date(change.detectedAt).toLocaleDateString()}</span>
    </div>
  );
};
