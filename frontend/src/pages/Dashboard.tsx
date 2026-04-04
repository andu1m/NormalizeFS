import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Building2, AlertTriangle, Activity, Zap, Loader } from 'lucide-react';
import { KpiCard } from '../components/dashboard/KpiCard';
import { RiskDistributionChart } from '../components/dashboard/RiskDistributionChart';
import { RiskGauge } from '../components/common/RiskGauge';
import { AlertFeed } from '../components/dashboard/AlertFeed';
import { SupplierMiniCard } from '../components/dashboard/SupplierMiniCard';
import { fetchSuppliers, fetchAllSignals } from '../data/api';
import { Supplier, Signal } from '../types';
import './Dashboard.css';

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      const [sups, sigs] = await Promise.all([fetchSuppliers(), fetchAllSignals()]);
      setSuppliers(sups);
      setSignals(sigs);
      setLoading(false);
    }
    load();
  }, []);

  if (loading) {
    return (
      <div className="dashboard-loading">
        <Loader className="spin" size={32} />
        <p>Loading pipeline data&hellip;</p>
      </div>
    );
  }

  // Calculations for KPIs
  const totalSuppliers = suppliers.length;
  const highRiskSuppliers = suppliers.filter(s => s.riskProfile.overallLabel === 'high' || s.riskProfile.overallLabel === 'critical');
  const avgRiskScore = totalSuppliers > 0 ? suppliers.reduce((acc, s) => acc + s.riskProfile.overall, 0) / totalSuppliers : 0;
  
  const recentSignals = signals.filter(s => s.severity === 'high' || s.severity === 'critical').slice(0, 5);

  const topAtRisk = [...suppliers].sort((a, b) => b.riskProfile.overall - a.riskProfile.overall).slice(0, 5);

  const countrySet = new Set(suppliers.map(s => s.country));

  // Sparkline mocks
  const spark1 = [12, 14, 15, 14, 16, 17, totalSuppliers];
  const spark2 = [4, 4, 3, 5, 4, 6, highRiskSuppliers.length];
  const spark3 = [0.4, 0.42, 0.45, 0.48, 0.47, 0.51, avgRiskScore];
  const spark4 = [5, 6, 8, 5, 9, 12, signals.length];

  return (
    <div className="dashboard-grid">
      <div className="kpi-row">
        <KpiCard 
          title="Total Suppliers" 
          value={totalSuppliers} 
          icon={<Building2 size={20} />} 
          deltaLabel={`Across ${countrySet.size} countries`} 
          sparklineData={spark1} 
        />
        <KpiCard 
          title="High-Risk Suppliers" 
          value={highRiskSuppliers.length} 
          icon={<AlertTriangle size={20} />} 
          deltaLabel={highRiskSuppliers.length > 0 ? `${highRiskSuppliers.length} need attention` : 'None detected'} 
          trend={highRiskSuppliers.length > 0 ? "worsening" : "stable"} 
          sparklineData={spark2} 
          sparklineColor="var(--color-danger)" 
        />
        <KpiCard 
          title="Avg Risk Score" 
          value={avgRiskScore.toFixed(2)} 
          icon={<Activity size={20} />} 
          deltaLabel={avgRiskScore > 0.4 ? "Elevated" : "Nominal"} 
          trend={avgRiskScore > 0.4 ? "worsening" : "stable"} 
          sparklineData={spark3} 
          sparklineColor="var(--color-warning)" 
        />
        <KpiCard 
          title="Active Signals" 
          value={signals.length} 
          icon={<Zap size={20} />} 
          deltaLabel={`${recentSignals.length} high severity`} 
          trend="stable" 
          sparklineData={spark4} 
        />
      </div>

      <div className="dashboard-row">
        <div className="dashboard-panel panel-60">
          <div className="panel-header">
            <h3 className="panel-title">Risk Distribution</h3>
          </div>
          <div className="panel-content" style={{ display: 'flex', alignItems: 'center' }}>
            <RiskDistributionChart suppliers={suppliers} />
          </div>
        </div>

        <div className="dashboard-panel panel-40">
          <div className="panel-header" style={{ justifyContent: 'center' }}>
            <h3 className="panel-title">Portfolio Health</h3>
          </div>
          <div className="panel-content" style={{ alignItems: 'center', justifyContent: 'center', padding: '24px 0' }}>
            <RiskGauge score={avgRiskScore} size={180} />
            <p style={{ marginTop: '24px', color: 'var(--color-text-secondary)', fontWeight: 500 }}>
              Health Score: {Math.round((1 - avgRiskScore) * 100)} / 100
            </p>
          </div>
        </div>
      </div>

      <div className="dashboard-row">
        <div className="dashboard-panel panel-60">
          <div className="panel-header">
            <h3 className="panel-title">Latest High-Severity Alerts</h3>
          </div>
          <div className="panel-content">
            <AlertFeed signals={recentSignals} suppliers={suppliers} />
          </div>
        </div>

        <div className="dashboard-panel panel-40">
          <div className="panel-header">
            <h3 className="panel-title">Top At-Risk Suppliers</h3>
            <button 
              style={{ color: 'var(--color-primary)', fontWeight: 600, fontSize: '0.85rem' }}
              onClick={() => navigate('/suppliers?sort=risk')}
            >
              View all &rarr;
            </button>
          </div>
          <div className="panel-content">
            {topAtRisk.map(sup => (
              <SupplierMiniCard key={sup.id} supplier={sup} />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
