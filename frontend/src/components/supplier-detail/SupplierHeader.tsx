import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronLeft, Scale, Download, Trash2, MapPin, Globe, Phone } from 'lucide-react';
import { Supplier } from '../../types';
import { deleteSupplier } from '../../data/api';
import { Badge } from '../common/Badge';
import { ConfidenceBar } from '../common/ConfidenceBar';
import './SupplierHeader.css';

interface SupplierHeaderProps {
  supplier: Supplier;
}

export const SupplierHeader: React.FC<SupplierHeaderProps> = ({ supplier }) => {
  const navigate = useNavigate();
  const { riskProfile } = supplier;

  const aggregateConfidence = riskProfile.overallConfidence;

  let riskVariant: any = 'success';
  if (riskProfile.overallLabel === 'critical') riskVariant = 'critical';
  else if (riskProfile.overallLabel === 'high') riskVariant = 'danger';
  else if (riskProfile.overallLabel === 'medium') riskVariant = 'warning';

  const handleDownloadPdf = () => {
    window.open(`http://localhost:8000/api/suppliers/${supplier.id}/pdf`, '_blank');
  };

  const handleDelete = async () => {
    if (window.confirm(`Are you sure you want to delete ${supplier.name}? This will remove it from the dashboard.`)) {
      try {
        await deleteSupplier(supplier.id);
        navigate('/');
      } catch (err) {
        alert('Failed to delete supplier: ' + err);
      }
    }
  };

  return (
    <div className="supplier-header-container">
      <button className="back-btn" onClick={() => navigate(-1)}>
        <ChevronLeft size={20} />
        Back
      </button>

      <div className="sh-main">
        <div className="sh-info">
          <h2 className="sh-name">{supplier.name}</h2>
          <div className="sh-meta">
            {supplier.parentName && <span className="sh-parent">Subsidiary of {supplier.parentName}</span>}
            <span className="sh-contact-line">
              <MapPin size={14} />
              {[supplier.street, supplier.city, supplier.countryName].filter(Boolean).join(', ')}
            </span>
            {supplier.websiteUrl && (
              <span className="sh-contact-line">
                <Globe size={14} />
                <a href={supplier.websiteUrl} target="_blank" rel="noopener noreferrer">{supplier.websiteUrl}</a>
              </span>
            )}
            {supplier.phone && (
              <span className="sh-contact-line">
                <Phone size={14} />
                {supplier.phone}
              </span>
            )}
          </div>
        </div>

        <div className="sh-stats">
          <div className="sh-badge-wrapper">
            <span className="sh-label">Overall Risk:</span>
            <Badge label={riskProfile.overallLabel} variant={riskVariant} />
            {riskProfile.dataQuality === 'insufficient' && <Badge label="Insufficient Data" variant="insufficient" />}
            {riskProfile.dataQuality === 'limited' && <Badge label="Limited Data" variant="warning" />}
          </div>
          <div className="sh-confidence">
            <ConfidenceBar score={aggregateConfidence} label="Data Confidence" dataQuality={riskProfile.dataQuality} />
          </div>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button
              className="sh-compare-btn"
              onClick={() => navigate(`/compare?ids=${supplier.id}`)}
              title="Compare side-by-side"
            >
              <Scale size={15} />
              Compare
            </button>
            <button
              className="sh-compare-btn"
              onClick={handleDownloadPdf}
              style={{ backgroundColor: '#1e40af', color: '#ffffff', borderColor: '#1e40af' }}
              title="Download Corporate PDF Report"
            >
              <Download size={15} />
              Report
            </button>
            <button
              className="sh-compare-btn"
              onClick={handleDelete}
              style={{ backgroundColor: 'var(--color-bg)', color: 'var(--color-critical)', borderColor: 'var(--color-border)' }}
              title="Delete Supplier"
            >
              <Trash2 size={15} />
              Delete
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
