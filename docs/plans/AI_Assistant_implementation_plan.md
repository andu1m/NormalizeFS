# AI Assistant — Implementation Plan

## Goal

Replace the current mock-only Assistant page with a fully functional AI procurement advisor that can query the live pipeline data, run analyses on demand, surface comparisons, and answer natural-language questions about every piece of data visible in the dashboard — all through a chat interface backed by an OpenRouter LLM with structured tool-calling.

---

## Architecture: "Agent with Tools" Pattern

The core idea is **not** to dump all 92 supplier reports into the LLM context (they'd exceed any context window). Instead, we give the LLM a **system prompt** describing its persona and a set of **backend tools** it can invoke. The LLM decides which tools to call, receives the results as structured JSON, and then formulates a human-readable answer.

```
┌──────────────────────────────────────────────────┐
│                React Frontend                     │
│  Assistant.tsx — chat UI                          │
│    ↓ POST /api/assistant/chat  { messages }       │
└───────────────────────┬──────────────────────────┘
                        ▼
┌──────────────────────────────────────────────────┐
│          FastAPI — /api/assistant/chat             │
│                                                    │
│  1. Receive conversation history                   │
│  2. Call OpenRouter with system prompt + tools     │
│  3. If LLM returns tool_calls:                     │
│       → Execute each tool locally (no LLM cost)    │
│       → Append tool results to messages            │
│       → Re-call OpenRouter for final answer        │
│  4. Return { role: 'assistant', content: '...' }   │
│                                                    │
│  Tool execution functions read from:               │
│    - _cached_reports (in-memory supplier data)      │
│    - run_single_supplier() for ad-hoc analysis      │
│    - find_internal_alternatives() for replacements  │
│    - check_sanctions() for sanctions lookup          │
└──────────────────────────────────────────────────┘
```

> [!IMPORTANT]
> The LLM **never** touches the database directly. Every tool is a Python function that queries in-memory data and returns sanitized JSON. The LLM only sees the tool results.

---

## Proposed Backend Tools (11 tools)

These are the functions the LLM can call. Each is registered in the OpenRouter `tools` array with a JSON Schema for its parameters.

### Tier 1 — Lookup tools (instant, no external calls)

| # | Tool Name | Description | Parameters | Returns |
|---|-----------|-------------|------------|---------|
| 1 | `get_supplier_summary` | Get a single supplier's full risk profile, signals, changes | `supplier_id` OR `supplier_name` (fuzzy match) | Condensed SupplierReport JSON |
| 2 | `search_suppliers` | Search/filter suppliers by name, category, country, risk level | `query?`, `category?`, `country?`, `risk_label?`, `limit?` | List of matching supplier summaries |
| 3 | `get_portfolio_stats` | Get dashboard-level KPIs: total suppliers, avg risk, risk distribution, top-at-risk | (none) | Portfolio analytics JSON |
| 4 | `get_signals_feed` | Get recent signals, optionally filtered by supplier, category, severity | `supplier_id?`, `category?`, `severity?`, `limit?` | List of Signal objects |
| 5 | `get_changes_feed` | Get recent change events, optionally filtered | `supplier_id?`, `dimension?`, `limit?` | List of ChangeEvent objects |
| 6 | `get_dimension_detail` | Get detailed breakdown of one risk dimension for a supplier | `supplier_id`, `dimension` | DimensionCard-level detail |
| 7 | `find_alternatives` | Find replacement suppliers in the same category with lower risk | `supplier_id` or `supplier_name` | Internal alternatives + LLM suggestions |
| 8 | `compare_suppliers` | Side-by-side comparison of 2-6 suppliers across all dimensions | `supplier_ids: list[str]` | Comparison matrix JSON (like Compare page) |
| 9 | `check_sanctions_status` | Check if a company appears in OpenSanctions | `company_name` | Sanctions hits list |

### Tier 2 — Action tools (trigger pipeline work)

| # | Tool Name | Description | Parameters | Returns |
|---|-----------|-------------|------------|---------|
| 10 | `analyze_company` | Run the full pipeline on a company not in the database | `company_name`, `country?` | Full SupplierReport JSON |
| 11 | `compare_with_analysis` | Analyze a new company AND compare it with existing suppliers | `new_company_name`, `compare_with_ids: list[str]` | Analysis + comparison |

---

## System Prompt Design

The system prompt establishes:

1. **Identity**: "You are the NormalizeFS Due Diligence AI, an expert procurement risk analyst for P&G"
2. **Capabilities**: What tools are available and when to use them
3. **Guardrails**: What the assistant must NOT do
4. **Output formatting**: How to structure responses for the chat UI

```
You are the NormalizeFS Due Diligence AI — an expert procurement risk analyst 
embedded in P&G's supplier risk monitoring dashboard.

CAPABILITIES:
- You have access to real-time risk data for {N} suppliers across {C} countries.
- You can look up any supplier's 6-dimension risk profile (financial, operational, 
  reputational, compliance, geopolitical, cyber).
- You can search, filter, and compare suppliers.
- You can analyze companies not yet in the database by running the full pipeline.
- You can find alternative suppliers when one is flagged.
- You can check sanctions databases.

RULES:
1. ALWAYS use your tools to get data. Never guess supplier scores or risk levels.
2. When a user asks about a specific supplier, ALWAYS call get_supplier_summary first.
3. When asked to find replacements, use find_alternatives.
4. When asked to compare, use compare_suppliers.
5. When asked about a company not in the database, use analyze_company.
6. Keep answers concise but substantive — you're advising a procurement director.
7. Always cite the data dimension and confidence level when reporting scores.
8. When confidence is low (< 0.3), EXPLICITLY warn the user.
9. NEVER fabricate risk scores, signals, or news articles.
10. If you don't have enough data to answer, say so honestly.

FORMAT:
- Use **bold** for company names and risk labels.
- Use bullet points for multi-item lists.
- Include the risk label (low/medium/high/critical) with scores.
- When linking to supplier pages, output: [View Details](/suppliers/{id})
```

---

## Guardrails & Constraints

| Constraint | Implementation |
|------------|----------------|
| **No hallucinated data** | System prompt rule #1 + tools always return real data |
| **Rate limiting** | Max 3 tool calls per turn, max 20 messages per conversation |
| **Token budget** | System prompt + condensed tool results only; never dump full reports |
| **Cost control** | Use `claude-3-haiku` (same model as LLM classifier) — $0.25/M input |
| **No destructive actions** | Tools are read-only except `analyze_company` which is idempotent |
| **Timeout** | 30s max per LLM call; tools have individual 15s timeouts |
| **Conversation memory** | Full conversation history sent each turn (client-side); server is stateless |
| **Input sanitization** | Strip HTML, limit input to 2000 chars per message |

---

## Proposed Changes

### Backend

---

#### [NEW] `src/intelligence/assistant_tools.py`
The core tool registry. Contains 11 Python functions that read from `_cached_reports` and other data sources. Each function:
- Accepts typed parameters
- Returns a JSON-serializable dict
- Has a `TOOL_SCHEMA` dict for OpenRouter's function-calling format

Key design: All tool functions accept a `cached_reports: list[SupplierReport]` parameter injected at call time. They never import `_cached_reports` directly — this keeps them testable and decoupled from the API layer.

#### [NEW] `src/intelligence/assistant_engine.py`
The orchestration engine. Handles:
1. Building the OpenRouter request (system prompt + tools + conversation history)
2. Executing the tool-call loop (max 3 iterations)
3. Injecting tool results back into the conversation
4. Returning the final assistant message

Uses a simple iterative loop:
```python
while True:
    response = call_openrouter(messages, tools)
    if response has tool_calls:
        for call in tool_calls:
            result = execute_tool(call.name, call.arguments)
            messages.append(tool_result_message(result))
        continue  # re-call LLM with tool results
    else:
        return response.content  # final answer
```

#### [MODIFY] `src/api.py`
Add one new endpoint:

```python
@app.post("/api/assistant/chat")
async def assistant_chat(req: AssistantRequest):
    """Process a chat message through the AI assistant."""
    ...
```

The endpoint receives the full conversation history and returns the assistant's reply. It injects `_cached_reports` into the tool functions.

---

### Frontend

---

#### [MODIFY] `frontend/src/pages/Assistant.tsx`
Replace the mock `setTimeout` logic with a real API call to `/api/assistant/chat`. Key changes:
- Send full conversation history on each message
- Handle streaming (if we add SSE) or loading state
- Parse markdown in responses (bold, links, bullet points)
- Render clickable supplier links (`[View Details](/suppliers/sup-1)`) as react-router `<Link>`s
- Update predefined questions to match real capabilities
- Add a "thinking" indicator that shows which tool is being called

#### [MODIFY] `frontend/src/data/api.ts`
Add the `sendAssistantMessage()` API client function.

#### [MODIFY] `frontend/src/pages/Assistant.css`
Polish the chat UI for richer content (tables, bold, links in responses).

---

## Example Conversation Flow

**User**: "I want to replace all the HP laptops in the company. What other laptop suppliers do we have?"

1. LLM receives message → identifies it needs to find IT suppliers
2. LLM calls `search_suppliers(category="it_software")`
3. Tool returns: Dell, Microsoft, Infosys, Palantir, etc.
4. LLM calls `compare_suppliers(supplier_ids=["sup-9", "sup-67", ...])`
5. Tool returns: comparison matrix with all 6 dimensions
6. LLM formulates response:

> Based on your IT/Software supplier portfolio, here are your options:
> 
> | Supplier | Overall Risk | Financial | Cyber | 
> |---|---|---|---|
> | **Dell GmbH** | 🟢 Low (0.18) | 0.12 | 0.15 |
> | **Microsoft Corp** | 🟢 Low (0.22) | 0.08 | 0.20 |
> | ...
> 
> **Dell GmbH** has the lowest overall risk at 0.18 with strong financials (Altman Z: 4.2, safe zone). Their cyber risk is slightly elevated due to a recent CVE disclosure but it's been patched.
>
> Would you like me to run a detailed analysis on any of these, or compare them side-by-side? [Compare Dell vs Microsoft](/compare?ids=sup-67,sup-9)

---

## Open Questions

> [!IMPORTANT]
> **Q1: Streaming vs. batch responses?** Tool calls can take 5-15 seconds (especially `analyze_company` which runs the full pipeline). Should we:
> - **(A)** Show a single "Thinking..." indicator and return the complete response at the end
> - **(B)** Stream partial updates via SSE ("Searching suppliers...", "Running analysis...", then the final answer)
> 
> Option A is simpler to implement. Option B gives a better UX but adds SSE complexity.

> [!IMPORTANT]
> **Q2: Conversation persistence?** Currently the plan is stateless (conversation history in React state, lost on page refresh). Should we persist conversations to Supabase so the manager can resume later?

> [!IMPORTANT]
> **Q3: Should the assistant be able to add companies to the watchlist?** This would be a "write" action. The current plan is read-only + analyze. Adding `add_to_watchlist` as a tool would let the user say "Add Dell to monitoring" in the chat.

> [!IMPORTANT]
> **Q4: Do you want the assistant accessible from other pages too?** E.g., a floating chat bubble on the Supplier Detail page where clicking "Ask about this supplier" pre-populates context. Or should it remain a dedicated `/assistant` page only?

---

## Verification Plan

### Automated Tests
- Unit tests for all 11 tool functions in `tests/intelligence/test_assistant_tools.py`
- Integration test: mock OpenRouter response with tool_calls, verify the engine executes tools and returns a formatted answer
- Edge cases: empty supplier list, supplier not found, analyze timeout

### Manual Verification
- Test the example conversation flow from above
- Test: "What's the overall portfolio health?" → should return dashboard KPIs
- Test: "Tell me about Microsoft's cyber risk" → should return cyber dimension detail
- Test: "Analyze Siemens AG" → should run pipeline and return results
- Test: "Compare Securitas France with Securitas Poland" → should return comparison
- Run the assistant and verify no hallucinated data appears in responses
