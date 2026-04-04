import { RiskProfile, RiskDimension } from '../types';

export const createRiskDimension = (
  score: number,
  confidence: number,
  trend: 'improving' | 'stable' | 'worsening',
  topFactors: string[]
): RiskDimension => ({
  score,
  confidence,
  trend,
  topFactors,
});

export const getRiskLabel = (score: number) => {
  if (score >= 0.8) return 'critical';
  if (score >= 0.6) return 'high';
  if (score >= 0.4) return 'medium';
  return 'low';
};

export const calculateOverallRisk = (dimensions: RiskDimension[]): number => {
  if (dimensions.length === 0) return 0;
  return dimensions.reduce((acc, dim) => acc + dim.score, 0) / dimensions.length;
};
