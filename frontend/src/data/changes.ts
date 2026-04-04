import { ChangeEvent } from '../types';

export const mockChanges: ChangeEvent[] = [
  {
    id: 'chg-1',
    supplierId: 'sup-1',
    type: 'changed',
    dimension: 'Operational',
    before: 'stable',
    after: 'worsening',
    detectedAt: '2026-04-01T09:00:00Z',
    explanation: 'Risk worsened due to confirmed factory shutdown in Shenzhen.',
    severity: 'high'
  },
  {
    id: 'chg-2',
    supplierId: 'sup-2',
    type: 'new',
    dimension: 'Financial',
    before: null,
    after: 'high risk',
    detectedAt: '2026-04-03T18:30:00Z',
    explanation: 'New financial risk detected following abrupt CFO departure.',
    severity: 'high'
  },
  {
    id: 'chg-3',
    supplierId: 'sup-3',
    type: 'resolved',
    dimension: 'Compliance',
    before: 'medium risk',
    after: 'low risk',
    detectedAt: '2026-02-21T10:00:00Z',
    explanation: 'Previous certification gap resolved by obtaining ISO 14001.',
    severity: 'low'
  },
  {
    id: 'chg-4',
    supplierId: 'sup-4',
    type: 'new',
    dimension: 'Cyber',
    before: null,
    after: 'critical risk',
    detectedAt: '2026-04-03T08:00:00Z',
    explanation: 'Ransomware threat actor claim elevated cyber risk from baseline.',
    severity: 'critical'
  },
  {
    id: 'chg-5',
    supplierId: 'sup-6',
    type: 'changed',
    dimension: 'Compliance',
    before: 'low risk',
    after: 'high risk',
    detectedAt: '2026-04-04T06:00:00Z',
    explanation: 'Compliance risk suddenly worsened due to sanctions evasion investigation.',
    severity: 'high'
  },
  {
    id: 'chg-6',
    supplierId: 'sup-7',
    type: 'new',
    dimension: 'Reputational',
    before: null,
    after: 'high risk',
    detectedAt: '2026-04-01T17:00:00Z',
    explanation: 'Spike in negative social media sentiment triggered reputational alert.',
    severity: 'high'
  }
];

export const getChangesBySupplier = (supplierId: string) => {
  return mockChanges.filter(c => c.supplierId === supplierId);
};
