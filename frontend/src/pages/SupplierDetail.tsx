import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { fetchSupplierById } from '../data/api';
import { Supplier } from '../types';
import { SupplierHeader } from '../components/supplier-detail/SupplierHeader';
import { RiskRadarChart } from '../components/supplier-detail/RiskRadarChart';
import { DimensionCard } from '../components/supplier-detail/DimensionCard';
import { SignalTimeline } from '../components/supplier-detail/SignalTimeline';
import { ChangeLog } from '../components/supplier-detail/ChangeLog';
import { AlternativesPanel } from '../components/supplier-detail/AlternativesPanel';
import { EmptyState } from '../components/common/EmptyState';
import './SupplierDetail.css';

export const SupplierDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [supplier, setSupplier] = useState<Supplier | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    if (id) {
      fetchSupplierById(id)
        .then(data => {
          if (mounted) {
            setSupplier(data || null);
            setLoading(false);
          }
        })
        .catch(err => {
          if (mounted) {
            console.error('Error fetching supplier:', err);
            setLoading(false);
          }
        });
    } else {
      setLoading(false);
    }
    return () => {
      mounted = false;
    };
  }, [id]);

  if (loading) {
    return <div className="sd-container">Loading supplier details...</div>;
  }

  if (!supplier) {
    return <EmptyState title="Supplier Not Found" description="The requested supplier ID doesn't exist." />;
  }

  const { riskProfile } = supplier;

  return (
    <div className="sd-container">
      <SupplierHeader supplier={supplier} />

      <div className="sd-section">
        <h3 className="section-title">Risk Profile</h3>
        <div className="sd-risk-grid">
          <div className="sd-radar-col">
            <div className="sd-card">
              <RiskRadarChart riskProfile={riskProfile} />
            </div>
          </div>
          <div className="sd-dimensions-col">
            <DimensionCard name="Financial" dimension={riskProfile.financial} supplierName={supplier.parentName || supplier.name} />
            <DimensionCard name="Operational" dimension={riskProfile.operational} supplierName={supplier.parentName || supplier.name} />
            <DimensionCard name="Reputational" dimension={riskProfile.reputational} supplierName={supplier.parentName || supplier.name} />
            <DimensionCard name="Compliance" dimension={riskProfile.compliance} supplierName={supplier.parentName || supplier.name} />
            <DimensionCard name="Geopolitical" dimension={riskProfile.geopolitical} supplierName={supplier.parentName || supplier.name} />
            <DimensionCard name="Cyber" dimension={riskProfile.cyber} supplierName={supplier.parentName || supplier.name} />
          </div>
        </div>
      </div>

      {/* Alternatives — shown only when supplier is high or critical risk */}
      {(riskProfile.overallLabel === 'high' || riskProfile.overallLabel === 'critical') && (
        <div className="sd-section">
          <h3 className="section-title">Alternative Suppliers</h3>
          <p className="section-subtitle">
            This supplier carries elevated risk. Consider these alternatives in the same category.
          </p>
          <AlternativesPanel
            supplierId={supplier.id}
            supplierName={supplier.parentName || supplier.name}
          />
        </div>
      )}

      <div className="sd-section">
        <h3 className="section-title">Change Detection</h3>
        <p className="section-subtitle">What changed since the last assessment run.</p>
        <div className="sd-card">
          <ChangeLog changes={supplier.changes} />
        </div>
      </div>

      <div className="sd-section">
        <h3 className="section-title">Signal Timeline</h3>
        <p className="section-subtitle">Aggregated events affecting this supplier.</p>
        <div className="sd-card">
          <SignalTimeline signals={supplier.signals} filteredArticles={supplier.filteredArticles} />
        </div>
      </div>
    </div>
  );
};
