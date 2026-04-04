# React Dashboard Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a production-grade React dashboard for P&G procurement managers that addresses Sub-Challenges 1 (Signal vs Noise), 3 (Risk Radar), 4 (Memory & Change Detection), and 5 (Dynamic Dashboard) from the hackathon brief. Every element is clickable and drills into a detail view. Non-technical users can understand everything at a glance.

**Aesthetic:** P&G corporate — primary blue (#003DA5), white backgrounds, clean cards with subtle shadows, no clutter. Dark mode toggle. DM Sans font. Accessible (WCAG AA contrast). No emojis — use Lucide icons.

**Architecture:** React 19 + TypeScript + React Router + Recharts + Lucide Icons. Mock data layer with TypeScript interfaces matching the ML team's future output. Every data type has a `confidence` field. Every entity is a clickable route.

---

## Data Model (create first — everything depends on this)

### Task 1: TypeScript Types + Mock Data

**Files:**
- Create: `src/types/index.ts`
- Create: `src/data/suppliers.ts`
- Create: `src/data/signals.ts`
- Create: `src/data/risks.ts`
- Create: `src/data/changes.ts`

**Types to define:**

```typescript
// Core entity
interface Supplier {
  id: string;
  name: string;           // legal entity name
  parentName: string;     // parent company
  country: string;        // ISO-2
  countryName: string;
  city: string;
  street: string;
  riskProfile: RiskProfile;
  signals: Signal[];
  changes: ChangeEvent[];
}

// Sub-challenge 3: Risk Radar
interface RiskProfile {
  overall: number;          // 0-1
  overallLabel: 'low' | 'medium' | 'high' | 'critical';
  financial: RiskDimension;
  operational: RiskDimension;
  reputational: RiskDimension;
  compliance: RiskDimension;
  geopolitical: RiskDimension;
  cyber: RiskDimension;
}

interface RiskDimension {
  score: number;            // 0-1
  confidence: number;       // 0-1 (how sure the model is)
  trend: 'improving' | 'stable' | 'worsening';
  topFactors: string[];     // plain-English explanations
}

// Sub-challenge 1: Signal vs Noise
interface Signal {
  id: string;
  supplierId: string;
  title: string;
  summary: string;         // 1-2 sentence plain-English explanation
  source: string;
  sourceType: 'official_filing' | 'news_wire' | 'industry_report' | 'blog' | 'social_media';
  date: string;
  relevanceScore: number;  // 0-1 (signal strength)
  category: 'financial' | 'operational' | 'reputational' | 'compliance' | 'geopolitical' | 'cyber';
  severity: 'low' | 'medium' | 'high' | 'critical';
  // Sub-challenge 2: fact vs opinion
  epistemic: 'fact' | 'opinion' | 'inference';
  epistemicConfidence: number;
  whyItMatters: string;    // plain English for a buyer
}

// Sub-challenge 4: Memory & Change Detection
interface ChangeEvent {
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
```

**Mock data:** Generate ~15 fully detailed suppliers from the Excel (mix of high/medium/low risk across US, CN, FR, RO, MX, PH, DE, IT), each with 3-8 signals and 1-4 change events. The data must feel realistic — use real-sounding headlines like "Factory shutdown in Shenzhen due to flooding" not "Test Signal 1".

---

## App Shell

### Task 2: Theme System + Layout Shell

**Files:**
- Create: `src/theme/colors.ts`
- Create: `src/theme/ThemeContext.tsx`
- Modify: `src/index.css` (global styles, DM Sans import, CSS variables)
- Modify: `src/App.tsx` (ThemeProvider + Router + Layout)
- Create: `src/components/layout/Sidebar.tsx`
- Create: `src/components/layout/Layout.tsx`
- Create: `src/components/layout/TopBar.tsx`

**Color system:**
```typescript
const colors = {
  light: {
    bg: '#F7F8FC',
    card: '#FFFFFF',
    text: '#0A1628',
    textSecondary: '#4A5568',
    textTertiary: '#8492A6',
    border: '#E2E8F0',
    primary: '#003DA5',     // P&G Blue
    primaryLight: '#E8EEFB',
    success: '#059669',
    warning: '#D97706',
    danger: '#DC2626',
    critical: '#7C2D12',
  },
  dark: {
    bg: '#0F1729',
    card: '#1A2332',
    text: '#F1F5F9',
    textSecondary: '#94A3B8',
    textTertiary: '#64748B',
    border: '#2D3748',
    primary: '#4A90D9',
    primaryLight: '#1E3A5F',
    success: '#34D399',
    warning: '#FBBF24',
    danger: '#F87171',
    critical: '#FB923C',
  }
};
```

**Sidebar:** Collapsed icon-only on narrow screens, expanded on wide. Items:
- Dashboard (Home icon)
- Suppliers (Building icon)
- Risk Radar (Shield icon)
- Signals (Zap icon)
- Changes (GitCompare icon)
- AI Assistant (MessageSquare icon)
- Settings gear at bottom (dark mode toggle inside)

**TopBar:** Page title + breadcrumb + search bar + dark mode toggle button + notification bell.

**Layout:** Sidebar left, TopBar top, content area scrollable. Clean 16px padding.

**Step:** Implement the full layout shell with router. Clicking sidebar items navigates. Placeholder `<h1>` on each page. Dark mode toggle works and persists to localStorage.

---

## Pages

### Task 3: Dashboard (Home) Page

**File:** `src/pages/Dashboard.tsx`
**Components to create:**
- `src/components/dashboard/KpiCard.tsx`
- `src/components/dashboard/RiskGauge.tsx`
- `src/components/dashboard/AlertFeed.tsx`
- `src/components/dashboard/SupplierMiniCard.tsx`
- `src/components/dashboard/RiskDistributionChart.tsx`

**Layout (top to bottom):**

**Row 1 — KPI Cards (4 cards, equal width):**
Each card has: icon, label, big number, delta badge (up/down arrow + %), sparkline.
- Total Suppliers: 91, across 18 countries
- High-Risk Alerts: count, with "+3 new this week" delta
- Avg Risk Score: 0.XX, with trend arrow
- Active Signals: count, "12 new in 24h"

**Row 2 — Two columns:**
- **Left (60%):** Risk Distribution — horizontal stacked bar chart (Recharts) showing how many suppliers fall into Low / Medium / High / Critical. Each segment clickable → navigates to Suppliers page pre-filtered by that risk level.
- **Right (40%):** Portfolio Risk Gauge — large donut/radial gauge showing overall portfolio health (0-100). Color shifts green→amber→red. Text center: "Portfolio Health Score: 72 / 100".

**Row 3 — Two columns:**
- **Left (60%):** Latest Alerts / Signals feed — list of the 5 most recent high-severity signals. Each card shows: supplier name (clickable → `/suppliers/:id`), signal title, severity badge, time ago, epistemic badge (Fact/Opinion/Inference). "View all →" link to Signals page.
- **Right (40%):** Top At-Risk Suppliers — list of 5 highest-risk suppliers. Each row: supplier name (clickable), country flag/code, overall risk score as a mini colored bar, trend arrow. "View all →" to Suppliers page sorted by risk.

**Every supplier name, risk category, and signal is a clickable link** that routes to the detail view.

---

### Task 4: Suppliers Page (Directory)

**File:** `src/pages/Suppliers.tsx`
**Components:**
- `src/components/suppliers/SupplierCard.tsx` (card view)
- `src/components/suppliers/SupplierRow.tsx` (table view)
- `src/components/suppliers/FilterBar.tsx`
- `src/components/common/RiskBadge.tsx`
- `src/components/common/ConfidenceBar.tsx`

**Layout:**
- **FilterBar (sticky top):** Search input, Country multi-select, Risk Level toggle buttons (Low/Med/High/Critical), Sort dropdown (Name / Risk Score / Country), View toggle (Grid cards / Table rows).
- **Grid view (default):** Cards in a responsive 3-4 column grid. Each card:
  - Supplier name (bold), parent company (smaller)
  - Country + city
  - Overall risk score as a horizontal colored bar with numeric label
  - Mini risk dimension bars (6 tiny bars: FIN/OPS/REP/CMP/GEO/CYB)
  - Trend indicator (arrow up/down/stable)
  - Confidence bar (how much data the model has)
  - Click anywhere → `/suppliers/:id`
- **Table view:** Compact rows with sortable columns. Same data, denser.
- **Bottom:** Pagination or infinite scroll.

---

### Task 5: Supplier Detail Page

**File:** `src/pages/SupplierDetail.tsx`
**Components:**
- `src/components/supplier-detail/SupplierHeader.tsx`
- `src/components/supplier-detail/RiskRadarChart.tsx`
- `src/components/supplier-detail/DimensionCard.tsx`
- `src/components/supplier-detail/SignalTimeline.tsx`
- `src/components/supplier-detail/ChangeLog.tsx`
- `src/components/supplier-detail/ConfidencePanel.tsx`

**Route:** `/suppliers/:id`

**Layout:**
- **Header bar:** Supplier name, parent, location, overall risk badge, confidence bar ("Data confidence: 78% — based on 14 sources"). Back button.

- **Row 1 — Risk Radar + Dimensions (2 columns):**
  - **Left:** Radar/Spider chart (Recharts RadarChart) with 6 axes: Financial, Operational, Reputational, Compliance, Geopolitical, Cyber. Each axis 0-1. Fill color shifts by overall risk.
  - **Right:** 6 Dimension Cards stacked in 2x3 grid. Each card:
    - Dimension name + icon
    - Score as gauge/circular progress (0.XX)
    - Confidence bar
    - Trend badge (Improving / Stable / Worsening)
    - Top 2 factors as bullet points (plain English)
    - Card is clickable → expands or scrolls to detailed view

- **Row 2 — Signal Timeline (full width):**
  - Vertical timeline of all signals for this supplier, newest first.
  - Each signal card: date, title, severity badge, epistemic badge (Fact/Opinion/Inference), source icon, "Why it matters" sentence, relevance score bar.
  - Filter chips at top: by category, by severity, by epistemic type.

- **Row 3 — Change Detection (full width):**
  - Sub-challenge 4 display. "What changed since last assessment"
  - Three columns: New | Changed | Resolved
  - Each change: icon, dimension, before→after diff, explanation, severity badge, date.
  - If no changes: "No changes detected since last assessment" with a green checkmark.

---

### Task 6: Risk Radar Page (Portfolio-Wide)

**File:** `src/pages/RiskRadar.tsx`
**Components:**
- `src/components/risk/RiskHeatmap.tsx`
- `src/components/risk/DimensionOverview.tsx`

**Layout:**
- **Header:** "Portfolio Risk Radar" + summary sentence ("4 suppliers at High risk, 2 with worsening trends")
- **Risk Heatmap:** Grid/table — rows = suppliers (sorted by risk), columns = 6 risk dimensions. Each cell is a colored square (green/amber/red/dark-red) with the score on hover. Click a cell → goes to that supplier's detail page scrolled to that dimension.
- **Dimension Overview Cards (below):** 6 cards, one per dimension. Each shows: avg score, worst supplier, best supplier, trend, count of suppliers above threshold. Click card → filters heatmap to that dimension.

---

### Task 7: Signals Page

**File:** `src/pages/Signals.tsx`
**Components:**
- `src/components/signals/SignalCard.tsx`
- `src/components/signals/SignalFilters.tsx`

**Layout:**
- **Filters (top sticky):** Search, Category chips, Severity chips, Epistemic type chips (Fact/Opinion/Inference), Date range, Sort (Relevance / Date / Severity).
- **Signal Feed:** Cards, each showing:
  - Supplier name (clickable → detail page)
  - Signal title (bold)
  - Summary (1-2 sentences)
  - Metadata row: source icon + name, date, severity badge, epistemic badge, relevance bar
  - "Why it matters" expandable section
  - Source credibility indicator (verified/unverified icon)
- **Right sidebar (optional):** Quick stats — signals by category pie chart, signals by severity bar chart.

---

### Task 8: Changes Page

**File:** `src/pages/Changes.tsx`
**Components:**
- `src/components/changes/ChangeCard.tsx`
- `src/components/changes/ChangeTimeline.tsx`

**Layout:**
- **Header:** "Change Detection — What's different since the last assessment"
- **Summary bar:** "12 new risks detected, 5 changes, 3 resolved" — each number is a clickable filter.
- **Three-tab view:** New | Changed | Resolved
- **Each tab:** List of change cards. Each card:
  - Supplier name (clickable)
  - Dimension badge
  - Before → After (if changed), or just the new/resolved state
  - Explanation in plain English
  - Severity badge
  - Date detected
- **Timeline view toggle:** Switch from card list to vertical timeline.

---

### Task 9: AI Assistant Page (Sub-Challenge 5)

**File:** `src/pages/Assistant.tsx`

**Layout:**
- Chat interface (same OpenRouter integration as before, but in React)
- Suggested questions as clickable chips
- Responses can include embedded mini-components (risk badges, supplier links)
- All supplier names in responses are clickable → navigate to detail page

---

## Shared Components

### Task 10: Shared UI Components

**Files:**
- `src/components/common/Badge.tsx` — severity/risk/epistemic badges
- `src/components/common/ConfidenceBar.tsx` — horizontal bar 0-100% with label
- `src/components/common/RiskGauge.tsx` — circular/semi-circular gauge
- `src/components/common/Sparkline.tsx` — tiny inline chart for KPI cards
- `src/components/common/TrendArrow.tsx` — up/down/stable with color
- `src/components/common/SearchInput.tsx` — styled search with icon
- `src/components/common/FilterChips.tsx` — toggleable chip group
- `src/components/common/Tooltip.tsx` — hover info tooltips
- `src/components/common/EmptyState.tsx` — "No results" illustration

---

## Implementation Order

**Batch 1 (Foundation):** Tasks 1-2 — Types, mock data, theme, layout shell, routing, dark mode
**Batch 2 (Core Pages):** Tasks 3-4 + 10 — Dashboard, Suppliers directory, shared components
**Batch 3 (Detail + Analysis):** Tasks 5-6 — Supplier detail (with radar, timeline, changes), Risk Radar portfolio view
**Batch 4 (Feed Pages):** Tasks 7-8 — Signals feed, Changes page
**Batch 5 (AI + Polish):** Task 9 — AI Assistant with OpenRouter

---

## Key Design Principles

1. **Every entity is clickable.** Supplier names, risk categories, signal cards, change events — all route to the relevant detail view.
2. **No raw numbers without context.** Every score has a label (Low/Medium/High), a color, and a confidence indicator.
3. **Explain everything.** Every risk factor shows "why it matters" in plain English. Every signal has a "why it matters" sentence. Every change has an explanation.
4. **Confidence is first-class.** Every score/assessment shows how confident the model is. A buyer should know the difference between "High risk (90% confident)" and "High risk (30% confident — limited data)".
5. **Trends matter.** Every dimension shows whether it's improving, stable, or worsening. Buyers care about direction, not just current state.
6. **P&G brand.** Blue (#003DA5) as primary, white cards, minimal borders, professional typography. No playful/startup aesthetics.
