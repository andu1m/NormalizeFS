import os
import re
import json
import uuid
import hashlib
import requests
from datetime import datetime
from pathlib import Path
from src.domain.models import Signal

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "anthropic/claude-3-haiku")

_CACHE_DIR = Path(__file__).parent.parent.parent / "data" / "llm_cache"

def llm_classify(article: dict, supplier_id: str, category: str = "other") -> Signal | None:
    """
    Use an LLM (Claude via OpenRouter) to classify a signal when the keyword classifier is uncertain.
    Follows the schema defined in docs/plans/ml_schema.md.
    """
    if not OPENROUTER_API_KEY:
        # Mock behavior if no API key is provided
        return _mock_llm_classify(article, supplier_id, category)
        
    title = article.get("title", "")
    description = article.get("description", "")
    content = article.get("content", "")
    full_text = f"{title}\n{description}\n{content}"

    # Generate cache key
    cache_key_str = f"{category}:{full_text}"
    cache_key = hashlib.md5(cache_key_str.encode("utf-8")).hexdigest()
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = _CACHE_DIR / f"{cache_key}.json"

    if cache_file.exists():
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                cached_data = json.load(f)
            return _build_signal(article, supplier_id, cached_data) if cached_data else None
        except Exception:
            pass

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
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": OPENROUTER_MODEL,
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Supplier Category: {category}\n\nArticle Text:\n{full_text}"}
                ]
            },
            timeout=15
        )
        response.raise_for_status()
        
        result_json = response.json()
        content_str = result_json["choices"][0]["message"]["content"]
        
        # Try to parse the response as JSON
        # Clean markdown codeblocks and leading/trailing text
        if content_str.strip().startswith('```'):
            lines = content_str.strip().split('\n')
            if lines[0].startswith('```'):
                lines = lines[1:]
            if lines[-1].startswith('```'):
                lines = lines[:-1]
            content_str = '\n'.join(lines).strip()
            
        start_idx = content_str.find('{')
        end_idx = content_str.rfind('}')
        if start_idx != -1 and end_idx != -1:
            content_str = content_str[start_idx:end_idx+1]
            
        data = json.loads(content_str)
        
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception as e:
            print(f"  [LLM] Error saving cache: {e}")

        if not data or "category" not in data:
            return None
            
        return _build_signal(article, supplier_id, data)
        
    except Exception as e:
        print(f"  [LLM] Error calling OpenRouter: {e}")
        return None

def _mock_llm_classify(article: dict, supplier_id: str, category: str) -> Signal | None:
    """Mock LLM classification for local testing without API keys."""
    # A simple mock that occasionally generates a signal
    title = article.get("title", "").lower()
    if "risk" in title or "delay" in title or "loss" in title:
        data = {
            "relevanceScore": 0.75,
            "category": "operational",
            "severity": "medium",
            "epistemic": "fact",
            "epistemicConfidence": 0.8,
            "whyItMatters": "Mocked LLM insight: Potential operational risk detected in recent news."
        }
        return _build_signal(article, supplier_id, data)
    return None

def _build_signal(article: dict, supplier_id: str, llm_data: dict) -> Signal:
    """Helper to assemble the Signal object from LLM output."""
    raw_date = article.get("publishedAt", "")
    try:
        date_str = datetime.fromisoformat(raw_date.replace("Z", "+00:00")).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (ValueError, TypeError):
        date_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")
        
    source_name = article.get("sourceName", "Unknown")
    url = article.get("url", "")
    
    # Infer source type
    name_lower = (source_name + " " + url).lower()
    source_type = "news_wire"
    if any(kw in name_lower for kw in ["sec.gov", "gov.", "official", "filing"]):
        source_type = "official_filing"
    elif any(kw in name_lower for kw in ["blog", "medium.com", "substack"]):
        source_type = "blog"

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
        category=llm_data.get("category", "operational"),
        severity=llm_data.get("severity", "medium"),
        epistemic=llm_data.get("epistemic", "inference"),
        epistemicConfidence=float(llm_data.get("epistemicConfidence", 0.5)),
        whyItMatters=llm_data.get("whyItMatters", "Important supplier update."),
    )
