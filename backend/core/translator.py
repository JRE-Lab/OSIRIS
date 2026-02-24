"""Multi-language NLP support using Claude for translation and analysis."""
from __future__ import annotations

import json
import logging

from backend.core.ai_engine import ai_engine, _check_budget, _record_cost
from backend.core.config import settings

logger = logging.getLogger(__name__)


async def detect_and_translate(text: str) -> dict:
    """Detect language and translate to English if needed."""
    if not settings.anthropic_api_key or not _check_budget():
        return {"original": text, "translated": text, "language": "unknown", "translated_by_ai": False}

    # Quick heuristic: if mostly ASCII, probably English
    ascii_ratio = sum(1 for c in text if ord(c) < 128) / max(len(text), 1)
    if ascii_ratio > 0.9:
        return {"original": text, "translated": text, "language": "en", "translated_by_ai": False}

    try:
        client = ai_engine._get_client()
        response = client.messages.create(
            model=settings.ai_model,
            max_tokens=1500,
            messages=[{"role": "user", "content": f"""Detect the language and translate to English. Return JSON only:
{{"language": "ISO 639-1 code", "language_name": "English name", "translated": "English translation", "confidence": 0.0-1.0}}

Text:
{text[:1000]}"""}],
        )
        cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
        _record_cost(cost)

        content = response.content[0].text.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0]
        result = json.loads(content)
        result["original"] = text
        result["translated_by_ai"] = True
        return result

    except Exception:
        logger.debug("Translation failed, returning original text")
        return {"original": text, "translated": text, "language": "unknown", "translated_by_ai": False}


async def analyze_sentiment(text: str) -> dict:
    """Analyze sentiment and threat indicators in text."""
    if not settings.anthropic_api_key or not _check_budget():
        return {"sentiment": "neutral", "threat_score": 0, "keywords": []}

    try:
        client = ai_engine._get_client()
        response = client.messages.create(
            model=settings.ai_model,
            max_tokens=500,
            messages=[{"role": "user", "content": f"""Analyze this intelligence text. Return JSON only:
{{"sentiment": "positive|negative|neutral|threatening", "threat_score": 0-100, "keywords": ["list", "of", "key", "entities"], "urgency": "low|medium|high|critical"}}

Text:
{text[:800]}"""}],
        )
        cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
        _record_cost(cost)

        content = response.content[0].text.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0]
        return json.loads(content)

    except Exception:
        return {"sentiment": "neutral", "threat_score": 0, "keywords": []}
