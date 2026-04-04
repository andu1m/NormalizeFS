import React from 'react';
import { ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react';

interface TrendArrowProps {
  trend: 'improving' | 'stable' | 'worsening';
  size?: number;
}

export const TrendArrow: React.FC<TrendArrowProps> = ({ trend, size = 16 }) => {
  if (trend === 'improving') {
    return <span style={{ color: 'var(--color-success)', display: 'inline-flex', alignItems: 'center' }}><ArrowDownRight size={size}/></span>;
    // Downwards means improving for risk, usually. Let's assume lower risk is better.
  }
  if (trend === 'worsening') {
    return <span style={{ color: 'var(--color-danger)', display: 'inline-flex', alignItems: 'center' }}><ArrowUpRight size={size}/></span>;
  }
  return <span style={{ color: 'var(--color-text-tertiary)', display: 'inline-flex', alignItems: 'center' }}><Minus size={size}/></span>;
};
