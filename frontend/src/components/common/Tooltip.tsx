import React, { ReactNode } from 'react';
import './Tooltip.css';

interface TooltipProps {
  content: string | ReactNode;
  children: ReactNode;
  position?: 'top' | 'bottom' | 'left' | 'right';
}

export const Tooltip: React.FC<TooltipProps> = ({ content, children, position = 'top' }) => {
  return (
    <div className="tooltip-container">
      {children}
      <div className={`tooltip-box tooltip-${position}`}>
        {content}
      </div>
    </div>
  );
};
