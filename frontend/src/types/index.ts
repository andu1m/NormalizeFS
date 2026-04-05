export interface FilteredArticle {
  title: string;
  source: string;
  url?: string;
  date?: string;
  filterReason: string;
}

export interface Supplier {
  id: string;
  name: string;           // legal entity name
  parentName: string;     // parent company
  category: string;
  country: string;        // ISO-2
  countryName: string;
  city: string;
  street: string;
  websiteUrl: string;
  phone: string;
  riskProfile: RiskProfile;
  signals: Signal[];
  changes: ChangeEvent[];
  filteredArticles?: FilteredArticle[];
}

export interface RiskProfile {
  overall: number;          // 0-1
  overallLabel: 'low' | 'medium' | 'high' | 'critical';
  overallConfidence: number; // 0-1 (weighted aggregate of dimension confidences)
  dataQuality: 'sufficient' | 'limited' | 'insufficient'; // data coverage indicator
  financial: RiskDimension;
  operational: RiskDimension;
  reputational: RiskDimension;
  compliance: RiskDimension;
  geopolitical: RiskDimension;
  cyber: RiskDimension;
}

export interface RiskDimension {
  score: number;            // 0-1
  confidence: number;       // 0-1 (how sure the model is)
  trend: 'improving' | 'stable' | 'worsening';
  topFactors: string[];     // plain-English explanations
}

export interface Signal {
  id: string;
  supplierId: string;
  title: string;
  summary: string;         // 1-2 sentence plain-English explanation
  source: string;
  sourceType: 'official_filing' | 'news_wire' | 'industry_report' | 'blog' | 'social_media';
  url?: string;            // original article URL (clickable source)
  sourceCredibility?: number; // 0-1 CRED-1 score
  date: string;
  relevanceScore: number;  // 0-1 (signal strength)
  category: 'financial' | 'operational' | 'reputational' | 'compliance' | 'geopolitical' | 'cyber';
  severity: 'low' | 'medium' | 'high' | 'critical';
  epistemic: 'fact' | 'opinion' | 'inference';
  epistemicConfidence: number;
  whyItMatters: string;    // plain English for a buyer
}

export interface ChangeEvent {
  id: string;
  supplierId: string;
  type: 'new' | 'changed' | 'resolved';
  dimension: string;
  before: string | null;
  after: string;
  detectedAt: string;
  explanation: string;     // why should the buyer care
  severity: 'low' | 'medium' | 'high' | 'critical';
}

export interface InternalAlternative {
  id: string;
  name: string;
  parentName: string;
  category: string;
  overallScore: number;
  overallLabel: 'low' | 'medium' | 'high' | 'critical';
  country: string;
  countryName: string;
}

export interface LLMSuggestion {
  name: string;
  rationale: string;
  website: string;
}

export interface AlternativesResponse {
  internal: InternalAlternative[];
  suggestions: LLMSuggestion[];
}
