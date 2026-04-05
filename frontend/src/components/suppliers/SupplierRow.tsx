import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Check } from 'lucide-react';
import { Supplier } from '../../types';
import { Badge } from '../common/Badge';
import { TrendArrow } from '../common/TrendArrow';

interface SupplierRowProps {
  supplier: Supplier;
  selectable?: boolean;
  selected?: boolean;
  onToggleSelect?: (id: string) => void;
}

export const SupplierRow: React.FC<SupplierRowProps> = ({ supplier, selectable, selected, onToggleSelect }) => {
  const navigate = useNavigate();
  const { riskProfile } = supplier;

  let riskColor = 'var(--color-success)';
  if (riskProfile.overallLabel === 'critical') riskColor = 'var(--color-critical)';
  else if (riskProfile.overallLabel === 'high') riskColor = 'var(--color-danger)';
  else if (riskProfile.overallLabel === 'medium') riskColor = 'var(--color-warning)';

  return (
    <tr 
      style={{ cursor: 'pointer', borderBottom: '1px solid var(--color-border)', transition: 'background-color 0.2s' }}
      onClick={() => navigate(`/suppliers/${supplier.id}`)}
      onMouseEnter={(e) => e.currentTarget.style.backgroundColor = 'var(--color-bg)'}
      onMouseLeave={(e) => e.currentTarget.style.backgroundColor = 'transparent'}
    >
      {selectable && (
        <td style={{ padding: '16px', width: '40px' }}>
          <div
            className={`compare-checkbox ${selected ? 'compare-checkbox--checked' : ''}`}
            style={{ position: 'relative', top: 'auto', right: 'auto' }}
            onClick={e => { e.stopPropagation(); onToggleSelect?.(supplier.id); }}
          >
            {selected && <Check size={14} />}
          </div>
        </td>
      )}
      <td style={{ padding: '16px', fontWeight: 600, color: 'var(--color-text)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          {supplier.name}
          {supplier.id.startsWith('watched-') && (
            <span style={{ fontSize: '0.7rem', fontWeight: 600, padding: '2px 7px', borderRadius: '99px', backgroundColor: 'rgba(99,102,241,0.12)', color: 'var(--color-primary, #6366f1)', whiteSpace: 'nowrap' }}>Watched</span>
          )}
        </div>
        <div style={{ fontSize: '0.75rem', fontWeight: 400, color: 'var(--color-text-tertiary)' }}>{supplier.parentName}</div>
        {supplier.category && <div style={{ fontSize: '0.70rem', fontWeight: 400, color: 'var(--color-text-secondary)', marginTop: '2px' }}>{supplier.category}</div>}
      </td>
      <td style={{ padding: '16px', color: 'var(--color-text-secondary)' }}>
        {supplier.country} - {supplier.city}
      </td>
      <td style={{ padding: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontWeight: 700, color: riskColor }}>{(riskProfile.overall * 100).toFixed(0)}</span>
          <TrendArrow trend={riskProfile.overall > 0.6 ? 'worsening' : 'stable'} />
        </div>
      </td>
      <td style={{ padding: '16px' }}>
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
          <Badge label={riskProfile.overallLabel} variant={riskProfile.overallLabel === 'critical' ? 'critical' : riskProfile.overallLabel === 'high' ? 'danger' : riskProfile.overallLabel === 'medium' ? 'warning' : 'success'} />
          {riskProfile.dataQuality === 'insufficient' && <Badge label="No Data" variant="insufficient" />}
        </div>
      </td>
      <td style={{ padding: '16px', color: riskProfile.dataQuality === 'insufficient' ? 'var(--color-warning)' : 'var(--color-text-secondary)', fontWeight: riskProfile.dataQuality === 'insufficient' ? 600 : 400 }}>
        {riskProfile.dataQuality === 'insufficient' ? '--' : `${Math.round(riskProfile.overallConfidence * 100)}%`}
      </td>
    </tr>
  );
};
