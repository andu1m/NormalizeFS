"""
LLM-based signal classifier — uses OpenRouter (Claude/Gemini) to classify
news articles into structured risk signals when the keyword classifier is uncertain.

Requires OPENROUTER_API_KEY in .env. If not set, returns None (no fake data).
"""
import os
import json
import uuid
import hashlib
import requests
from datetime import datetime
from src.domain.models import Signal
from src.db import supabase_client

# Read lazily inside llm_classify() so load_dotenv() in api.py always runs first.
# OpenRouter model IDs do NOT use date suffixes (e.g. "anthropic/claude-3-haiku", not "...-20240307").
# Override via OPENROUTER_MODEL in .env.
_DEFAULT_MODEL = "anthropic/claude-sonnet-4-5"



def llm_classify(article: dict, supplier_id: str, category: str = "other") -> Signal | None:
    """
    Use an LLM (Claude via OpenRouter) to classify a signal when the keyword classifier is uncertain.

    Returns None if:
    - No API key is configured
    - The LLM determines the article is noise
    - Any API error occurs
    """
    # Read lazily so load_dotenv() in api.py always wins regardless of import order
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    model = os.getenv("OPENROUTER_MODEL", _DEFAULT_MODEL)

    if not api_key:
        return None

    title = article.get("title", "")
    description = article.get("description", "")
    content = article.get("content", "")
    full_text = f"{title}\n{description}\n{content}"

    # Generate cache key from category + article text
    cache_key_str = f"{category}:{full_text}"
    cache_key = hashlib.md5(cache_key_str.encode("utf-8")).hexdigest()

    cached_data = supabase_client.llm_cache_get(cache_key)
    if cached_data is not None:
        return _build_signal(article, supplier_id, cached_data) if cached_data else None

    system_prompt = '''You are an AI Procurement Risk Analyst. I will provide you with a raw news article about a supplier.

TASKS:
1. Determine if this article is noise or a valid risk signal. If noise, return an empty object {}.
2. Classify the epistemic validity ("fact", "opinion", or "inference").
3. Provide a "severity" classification ("low", "medium", "high", "critical").
4. Summarize "whyItMatters" in one sentence tailored to a supply chain manager deciding whether to drop the vendor.

OUTPUT FORMAT: You must strictly reply in valid JSON adhering to our internal schema rules.
The JSON must contain these exact fields if it is a valid risk signal:
{
  "relevanceScore": 0.85, 
  "category": "<ONE OF: financial, operational, reputational, compliance, geopolitical, cyber>",
  "severity": "<ONE OF: low, medium, high, critical>",
  "epistemic": "<ONE OF: fact, opinion, inference>",
  "epistemicConfidence": 0.9,
  "whyItMatters": "<explanation>"
}
If it is noise, return:
{}
'''

    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "temperature": 0.1,
                # response_format is intentionally omitted: it is an OpenAI-specific
                # parameter that Claude and most OpenRouter models reject with 400.
                # The system prompt already instructs strict JSON output.
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Supplier Category: {category}\n\nArticle Text:\n{full_text}"}
                ]
            },
            timeout=15
        )
        if not response.ok:
            print(f"  [LLM] HTTP {response.status_code}: {response.text[:200]}")
            return None

        result_json = response.json()
        content_str = result_json["choices"][0]["message"]["content"]

        # Clean markdown codeblocks that some models wrap around JSON
        if content_str.strip().startswith('```'):
            lines = content_str.strip().split('\n')
            if lines[0].startswith('```'):
                lines = lines[1:]
            if lines[-1].startswith('```'):
                lines = lines[:-1]
            content_str = '\n'.join(lines).strip()

        # Extract JSON object from response
        start_idx = content_str.find('{')
        end_idx = content_str.rfind('}')
        if start_idx != -1 and end_idx != -1:
            content_str = content_str[start_idx:end_idx+1]

        data = json.loads(content_str)

        # Cache the result (even empty ones to avoid re-querying noise)
        supabase_client.llm_cache_set(cache_key, data)

        if not data or "category" not in data:
            return None

        return _build_signal(article, supplier_id, data)

    except requests.exceptions.RequestException as e:
        body = e.response.text[:200] if hasattr(e, "response") and e.response is not None else ""
        print(f"  [LLM] Request error: {e} {body}")
        return None
    except Exception as e:
        print(f"  [LLM] Unexpected error: {e}")
        return None


def _build_signal(article: dict, supplier_id: str, llm_data: dict) -> Signal:
    """Assemble the Signal object from LLM output + article metadata."""
    raw_date = article.get("publishedAt", "")
    try:
        date_str = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError):
        date_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")

    source_name = article.get("sourceName", "Unknown")
    url = article.get("url", "")

    # Infer source type from publisher name/URL
    name_lower = (source_name + " " + url).lower()
    source_type = "news_wire"
    if any(kw in name_lower for kw in ["sec.gov", "gov.", "official", "filing"]):
        source_type = "official_filing"
    elif any(kw in name_lower for kw in ["blog", "medium.com", "substack"]):
        source_type = "blog"

    _VALID_CATEGORIES = {"financial", "operational", "reputational", "compliance", "geopolitical", "cyber"}
    _CATEGORY_ALIASES = {
        "legal": "compliance", "regulatory": "compliance", "sanctions": "compliance",
        "security": "cyber", "technology": "cyber", "it": "cyber",
        "environmental": "operational", "supply_chain": "operational",
    }
    raw_category = llm_data.get("category", "operational")
    category_val = raw_category if raw_category in _VALID_CATEGORIES else _CATEGORY_ALIASES.get(raw_category, "operational")

    return Signal(
        id=f"sig-{uuid.uuid4().hex[:12]}",
        supplierId=supplier_id,
        title=article.get("title", "")[:200],
        summary=article.get("description", article.get("title", ""))[:300],
        source=source_name,
        sourceType=source_type,
        url=url,
        sourceCredibility=article.get("sourceCredibility", 0.5),
        date=date_str,
        relevanceScore=float(llm_data.get("relevanceScore", 0.5)),
        category=category_val,
        severity=llm_data.get("severity", "medium"),
        epistemic=llm_data.get("epistemic", "inference"),
        epistemicConfidence=float(llm_data.get("epistemicConfidence", 0.5)),
        whyItMatters=llm_data.get("whyItMatters", "Important supplier update."),
    )
