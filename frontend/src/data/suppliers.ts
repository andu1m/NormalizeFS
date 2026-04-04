import { Supplier, RiskProfile } from '../types';
import { getSignalsBySupplier } from './signals';
import { getChangesBySupplier } from './changes';
import { getRiskLabel } from './risks';

const baseSuppliers = [
  {
    id: 'sup-1',
    name: 'Shenzhen Alpha Tech Manufacturing Co., Ltd.',
    parentName: 'Alpha Technologies Group',
    country: 'CN',
    countryName: 'China',
    city: 'Shenzhen',
    street: 'Hi-Tech Industrial Park, Nanshan District'
  },
  {
    id: 'sup-2',
    name: 'Global Logistics Solutions Inc.',
    parentName: 'GLS Holdings',
    country: 'US',
    countryName: 'United States',
    city: 'Chicago',
    street: '150 N Riverside Plaza'
  },
  {
    id: 'sup-3',
    name: 'EuroPack Innovations GmbH',
    parentName: 'EuroPack SE',
    country: 'DE',
    countryName: 'Germany',
    city: 'Munich',
    street: 'Werner-Heisenberg-Allee 25'
  },
  {
    id: 'sup-4',
    name: 'Carpathian Transport Network SRL',
    parentName: 'CTN Group',
    country: 'RO',
    countryName: 'Romania',
    city: 'Bucharest',
    street: 'Bulevardul Unirii 12'
  },
  {
    id: 'sup-5',
    name: 'Nexus Materials S.p.A.',
    parentName: 'Nexus Global',
    country: 'IT',
    countryName: 'Italy',
    city: 'Milan',
    street: 'Via Monte Napoleone 8'
  },
  {
    id: 'sup-6',
    name: 'Trans-Pacific Textiles Inc.',
    parentName: 'Pacific Rim Holdings',
    country: 'PH',
    countryName: 'Philippines',
    city: 'Manila',
    street: 'Makati Central Business District'
  },
  {
    id: 'sup-7',
    name: 'Sistemas Plásticos C.V.',
    parentName: 'Sistemas Group',
    country: 'MX',
    countryName: 'Mexico',
    city: 'Monterrey',
    street: 'Avenida Constitución'
  },
  {
    id: 'sup-8',
    name: 'Lumière Fragrances S.A.',
    parentName: 'Lumière International',
    country: 'FR',
    countryName: 'France',
    city: 'Paris',
    street: 'Avenue des Champs-Élysées'
  },
  {
    id: 'sup-9',
    name: 'Pioneer Chemicals Ltd.',
    parentName: 'Pioneer Group',
    country: 'US',
    countryName: 'United States',
    city: 'Houston',
    street: '1000 Louisiana St'
  },
  {
    id: 'sup-10',
    name: 'Guangzhou Biotech Enterprises',
    parentName: 'Guangzhou Pharma Corp',
    country: 'CN',
    countryName: 'China',
    city: 'Guangzhou',
    street: 'Science City, Huangpu District'
  },
  {
    id: 'sup-11',
    name: 'Bavarian Glassworks',
    parentName: 'Glassworks Europe',
    country: 'DE',
    countryName: 'Germany',
    city: 'Nuremberg',
    street: 'Glasstraße 1'
  },
  {
    id: 'sup-12',
    name: 'Romanian Timber Suppliers',
    parentName: 'Balkan Wood Inc.',
    country: 'RO',
    countryName: 'Romania',
    city: 'Cluj-Napoca',
    street: 'Strada Sindicatelor'
  },
  {
    id: 'sup-13',
    name: 'Milan Automotive Parts',
    parentName: 'MAP Holdings',
    country: 'IT',
    countryName: 'Italy',
    city: 'Turin',
    street: 'Via Nizza'
  },
  {
    id: 'sup-14',
    name: 'Manila Shipping Co.',
    parentName: 'MSC Services',
    country: 'PH',
    countryName: 'Philippines',
    city: 'Cebu',
    street: 'Port Area'
  },
  {
    id: 'sup-15',
    name: 'Monterrey Steel Works',
    parentName: 'Mexican Steel Corp',
    country: 'MX',
    countryName: 'Mexico',
    city: 'Saltillo',
    street: 'Boulevard Venustiano Carranza'
  }
];

// Helper to generate a semi-random risk profile based on id
const generateRiskProfile = (id: string, index: number): RiskProfile => {
  // Let's create varying risk profiles.
  let financial = 0.2;
  let operational = 0.3;
  let reputational = 0.1;
  let compliance = 0.2;
  let geopolitical = 0.2;
  let cyber = 0.4;
  
  if (index === 0) { // sup-1: heavy operational risk from flooding
    operational = 0.85;
    financial = 0.6;
    reputational = 0.4;
  } else if (index === 1) { // sup-2: high financial risk
    financial = 0.9;
    reputational = 0.5;
  } else if (index === 3) { // sup-4: high cyber risk
    cyber = 0.95;
    operational = 0.7;
  } else if (index === 5) { // sup-6: compliance / sanctions risk
    compliance = 0.98;
    reputational = 0.8;
  } else if (index === 6) { // sup-7: reputational risk (labor conditions)
    reputational = 0.85;
    operational = 0.6;
  } else if (index % 3 === 0) { // Moderate generic risk
    financial = 0.45;
    operational = 0.55;
    compliance = 0.3;
  }

  const overall = (financial + operational + reputational + compliance + geopolitical + cyber) / 6;

  return {
    overall,
    overallLabel: getRiskLabel(overall),
    financial: {
      score: financial,
      confidence: 0.8 + (index * 0.01 % 0.2),
      trend: financial > 0.6 ? 'worsening' : 'stable',
      topFactors: financial > 0.6 ? ['Declining working capital', 'Late payment trends detected'] : ['Stable cash flow']
    },
    operational: {
      score: operational,
      confidence: 0.9,
      trend: operational > 0.6 ? 'worsening' : (operational < 0.3 ? 'improving' : 'stable'),
      topFactors: operational > 0.6 ? ['Facility closures reported', 'Supply chain delays at major ports'] : ['Consistent delivery rates']
    },
    reputational: {
      score: reputational,
      confidence: 0.7,
      trend: reputational > 0.5 ? 'worsening' : 'stable',
      topFactors: reputational > 0.6 ? ['Negative media sentiment spiked in last 30 days', 'Labor controversy allegations'] : ['Low controversy presence']
    },
    compliance: {
      score: compliance,
      confidence: 0.95,
      trend: compliance > 0.6 ? 'worsening' : 'stable',
      topFactors: compliance > 0.6 ? ['Potential involvement in sanctioned entities', 'Missing renewed environmental filings'] : ['All basic compliance met']
    },
    geopolitical: {
      score: geopolitical,
      confidence: 0.6,
      trend: 'stable',
      topFactors: ['Export restriction changes in operating regions']
    },
    cyber: {
      score: cyber,
      confidence: 0.8,
      trend: cyber > 0.6 ? 'worsening' : 'stable',
      topFactors: cyber > 0.6 ? ['Chatter detected on leak sites', 'Outdated web infrastructure'] : ['No recent breaches reported']
    }
  };
};

export const mockSuppliers: Supplier[] = baseSuppliers.map((base, idx) => ({
  ...base,
  category: 'other',
  riskProfile: generateRiskProfile(base.id, idx),
  signals: getSignalsBySupplier(base.id),
  changes: getChangesBySupplier(base.id)
}));

export const getSupplierById = (id: string) => mockSuppliers.find(s => s.id === id);
