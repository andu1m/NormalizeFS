import React from 'react';
import { ChangeEvent } from '../../types';
import { ChangeCard } from './ChangeCard';
import './ChangeTimeline.css';

interface ChangeTimelineProps {
  changes: ChangeEvent[];
}

export const ChangeTimeline: React.FC<ChangeTimelineProps> = ({ changes }) => {
  return (
    <div className="ct-container">
      {changes.map((change, index) => (
        <div key={change.id} className="ct-item">
          <div className="ct-node-col">
            <div className="ct-node" />
            {index !== changes.length - 1 && <div className="ct-line" />}
          </div>
          <div className="ct-content-col">
            <ChangeCard change={change} />
          </div>
        </div>
      ))}
    </div>
  );
};
