from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from backend.core.config import settings

logger = logging.getLogger(__name__)

# Track daily spend
_daily_spend: dict[str, float] = {}


def _today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _check_budget() -> bool:
    key = _today_key()
    spent = _daily_spend.get(key, 0.0)
    return spent < settings.ai_daily_budget_usd


def _text(response) -> str:
    """Join the text parts of a reply, skipping any other kind of block."""
    return "".join(block.text for block in response.content if block.type == "text")


def _record_cost(cost: float):
    key = _today_key()
    _daily_spend[key] = _daily_spend.get(key, 0.0) + cost


class AIEngine:
    """Claude API integration for intelligence analysis."""

    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not settings.anthropic_api_key:
                raise RuntimeError("ANTHROPIC_API_KEY not configured")
            import anthropic
            self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        return self._client

    async def extract_entities(self, text: str, context: str = "") -> list[dict]:
        """Extract entities (people, orgs, locations, wallets) from text."""
        if not _check_budget():
            logger.warning("AI daily budget exceeded, skipping entity extraction")
            return []

        prompt = f"""Extract all named entities from the following intelligence text.
Return a JSON array of objects with fields: name, type (person|org|location|wallet|vessel|frequency|country), confidence (0.0-1.0).

Context: {context}

Text:
{text}

Return ONLY valid JSON array, no other text."""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            # Estimate cost (~$3/MTok input, ~$15/MTok output for Sonnet)
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)

            content = _text(response).strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0]
            return json.loads(content)
        except Exception:
            logger.exception("Entity extraction failed")
            return []

    async def generate_threat_brief(
        self, signals: list[dict], module: str = "", focus: str = ""
    ) -> str:
        """Generate a BLUF-style intelligence brief from recent signals."""
        if not _check_budget():
            return "**AI budget exceeded.** Manual analysis required."

        signals_text = json.dumps(signals[:50], indent=2, default=str)
        prompt = f"""You are an all-source intelligence analyst. Generate a concise BLUF (Bottom Line Up Front) threat brief.

Module focus: {module or 'cross-module'}
Analysis focus: {focus or 'general threat landscape'}

Recent intelligence signals:
{signals_text}

Format:
## BLUF
[1-2 sentence bottom line]

## Key Indicators
[Bullet points of top 3-5 indicators with severity]

## Assessment
[2-3 paragraph analysis with confidence levels (HIGH/MEDIUM/LOW)]

## Recommended Actions
[Bullet points]

## Information Gaps
[What we don't know]"""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("Threat brief generation failed")
            return "**Error generating AI brief.** Check API key and budget."

    async def analyze_anomaly(self, alert_data: dict, context: str = "") -> str:
        """Explain why an alert was triggered and suggest investigation steps."""
        if not _check_budget():
            return "AI budget exceeded."

        prompt = f"""You are a financial/cyber intelligence analyst. Explain this alert in plain language
and suggest investigation steps.

Alert data:
{json.dumps(alert_data, indent=2, default=str)}

Additional context: {context}

Provide:
1. Plain-language explanation of what was detected
2. Why this is suspicious (or might not be)
3. Recommended investigation steps
4. Confidence assessment"""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("Anomaly analysis failed")
            return "Error analyzing anomaly."

    async def generate_full_intel_report(
        self, params: dict, signals: list[dict]
    ) -> str:
        """Generate a comprehensive multi-audience intelligence report using the full BLUF template."""
        if not _check_budget():
            return "**AI budget exceeded.** Manual analysis required."

        signals_text = json.dumps(signals[:100], indent=2, default=str)

        kiq_section = ""
        for i in range(1, 6):
            kiq = params.get(f"kiq_{i}", "")
            if kiq:
                kiq_section += f"\n  KIQ {i}: {kiq}"

        decisions_section = ""
        for audience, key in [("DoD / National Security", "decision_dod"), ("Tactical / Field Operators", "decision_tactical"), ("Investor / Financial", "decision_investor"), ("Executive / Policy", "decision_executive")]:
            val = params.get(key, "")
            if val:
                decisions_section += f"\n  {audience}: {val}"

        emphasis_list = ", ".join(params.get("emphasis", [])) or "all domains"

        prompt = f"""You are a senior all-source intelligence analyst producing a comprehensive intelligence assessment for multiple audiences. This report will be used by decision-makers across government, military, financial, and executive leadership.

=== REPORT PARAMETERS ===
Title: {params.get('title', 'Intelligence Assessment')}
Area / Topic: {params.get('area_topic', 'Cross-domain threat landscape')}
Time Window: Last {params.get('time_window_hours', 72)} hours
Forecast Horizon: {params.get('forecast_horizon', '30 days')}
Geographic Scope: {params.get('geographic_scope', 'Global')}
Required Emphasis: {emphasis_list}
Constraints: {params.get('constraints', 'None specified')}

Key Intelligence Questions (KIQs):{kiq_section or ' None specified — use general threat assessment'}

Decisions to Support:{decisions_section or ' General situational awareness'}

=== INTELLIGENCE DATA ===
The following are recent signals from our all-source collection:
{signals_text}

=== OUTPUT FORMAT ===

Produce a COMPREHENSIVE intelligence report (aim for 3000-5000 words) using the following structure. Be specific, cite signal data, use analytic confidence levels (HIGH/MODERATE/LOW with basis), and provide actionable intelligence.

# {params.get('title', 'Intelligence Assessment')}
**Classification:** UNCLASSIFIED // FOR OFFICIAL USE ONLY
**DTG:** [current date-time group]
**Prepared by:** OSIRIS (Operational Signal Integration, Reporting & Intelligence Synthesis)

---

## EXECUTIVE SUMMARY (BLUF)
[2-3 sentences. Bottom Line Up Front. State the most critical finding and its implications.]

## SCOPE & METHODOLOGY
[Brief description of sources, collection window, analytical methods used]

---

## SECTION I: CURRENT SITUATION ASSESSMENT

### 1.1 Threat Environment Overview
[Comprehensive analysis of the current threat landscape within the specified area/topic]

### 1.2 Key Actor Assessment
[Analysis of relevant threat actors, their capabilities, intentions, and recent activities]

### 1.3 Critical Indicators & Warnings (I&W)
[Table format: Indicator | Status | Trend | Confidence]

---

## SECTION II: KEY INTELLIGENCE QUESTIONS (KIQ) ANALYSIS

[For each KIQ provided, create a dedicated subsection with:
- Direct answer to the question
- Supporting evidence from signals
- Analytic confidence level with reasoning
- Information gaps that affect the assessment]

---

## SECTION III: MULTI-AUDIENCE DECISION SUPPORT

### 3.1 DoD / National Security Implications
[Military and national security analysis, force posture considerations, adversary capabilities]

### 3.2 Tactical / Field Operator Guidance
[Operational-level actionable intelligence, TTPs to watch for, force protection measures]

### 3.3 Financial / Investor Risk Assessment
[Market implications, sanctions exposure, supply chain risks, economic indicators]

### 3.4 Executive / Policy Recommendations
[Strategic-level policy implications, diplomatic considerations, resource allocation recommendations]

---

## SECTION IV: TREND ANALYSIS & FORECASTING

### 4.1 Short-term Outlook (1-7 days)
[Near-term assessment with specific indicators to monitor]

### 4.2 Medium-term Forecast ({params.get('forecast_horizon', '30 days')})
[Scenario-based analysis: Most Likely, Most Dangerous, Best Case]

### 4.3 Long-term Strategic Implications
[Structural trends and their implications]

---

## SECTION V: COLLECTION GAPS & RECOMMENDED COLLECTION

### 5.1 Information Gaps
[What we don't know that we need to know]

### 5.2 Recommended Collection Priorities
[Specific collection requirements to fill gaps, by INT discipline (HUMINT, SIGINT, OSINT, GEOINT, MASINT)]

---

## ANNEXES

### Annex A: Source Summary & Reliability
[Brief assessment of sources used and their reliability]

### Annex B: Analytic Confidence Framework
- HIGH: Multiple independent sources corroborate. Assessment unlikely to change.
- MODERATE: Based on credible sources but with gaps. Assessment could change with new information.
- LOW: Limited or fragmented sourcing. Assessment is preliminary and subject to significant revision.

### Annex C: Indicator Watchlist
[Specific indicators that would change the assessment if observed]

---
**END OF REPORT**
"""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=8000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("Full intelligence report generation failed")
            return "**Error generating intelligence report.** Check API key and budget."

    async def run_ach(
        self, hypotheses: list[str], evidence: list[dict], context: str = ""
    ) -> str:
        """Run Analysis of Competing Hypotheses (ACH) — a core SAT method."""
        if not _check_budget():
            return "**AI budget exceeded.** Manual ACH required."

        evidence_text = json.dumps(evidence[:30], indent=2, default=str)
        hypotheses_text = "\n".join(f"  H{i+1}: {h}" for i, h in enumerate(hypotheses))

        prompt = f"""You are a senior intelligence analyst performing an Analysis of Competing Hypotheses (ACH).

Context: {context or 'General intelligence assessment'}

HYPOTHESES:
{hypotheses_text}

EVIDENCE:
{evidence_text}

Perform a rigorous ACH analysis:

## ACH Consistency Matrix
Create a matrix showing each evidence item's consistency with each hypothesis.
Use: ++ (strongly supports), + (consistent), -- (strongly contradicts), - (inconsistent), N/A (not applicable)

| Evidence | {' | '.join(f'H{i+1}' for i in range(len(hypotheses)))} |
|----------|{'|'.join(['---'] * len(hypotheses))}|
[Fill in the matrix]

## Hypothesis Ranking
Rank hypotheses from most to least likely. The hypothesis with the fewest inconsistencies is preferred (focus on disconfirming evidence).

For each hypothesis:
- Inconsistency count
- Key supporting evidence
- Key contradicting evidence
- Confidence level (HIGH/MODERATE/LOW)

## Key Assumptions
List the critical assumptions underlying the top-ranked hypothesis.

## Information Gaps
What additional evidence would help discriminate between hypotheses?

## Assessment
State the most likely hypothesis with confidence level and reasoning."""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("ACH analysis failed")
            return "**Error running ACH analysis.** Check API key and budget."

    async def check_key_assumptions(
        self, assessment: str, signals: list[dict]
    ) -> str:
        """Run a Key Assumptions Check (KAC) — validates analytical assumptions."""
        if not _check_budget():
            return "**AI budget exceeded.** Manual assumptions check required."

        signals_text = json.dumps(signals[:30], indent=2, default=str)

        prompt = f"""You are a senior intelligence analyst performing a Key Assumptions Check (KAC).

ASSESSMENT TO EVALUATE:
{assessment[:3000]}

SUPPORTING INTELLIGENCE:
{signals_text}

Perform a rigorous Key Assumptions Check:

## Identified Assumptions
List every assumption (explicit and implicit) in the assessment. For each:
- The assumption statement
- Whether it is explicitly stated or implicit
- How critical it is to the conclusion (Critical / Important / Minor)

## Assumption Validity Assessment
For each critical assumption:
- **Evidence supporting the assumption**
- **Evidence contradicting the assumption**
- **Validity rating**: Well-supported / Uncertain / Questionable / Unsupported
- **What would change if this assumption is wrong?**

## Linchpin Assumptions
Identify 1-3 "linchpin" assumptions that, if wrong, would fundamentally change the assessment.

## Revised Confidence
Based on the assumptions check, should the original assessment's confidence level be:
- Maintained (assumptions are well-supported)
- Lowered (key assumptions are uncertain)
- Significantly lowered (linchpin assumptions are questionable)

## Recommended Actions
What collection or analysis would help validate the most critical assumptions?"""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("Key assumptions check failed")
            return "**Error running assumptions check.** Check API key and budget."

    async def generate_bluf_brief(
        self, signals: list[dict], module: str = "", focus: str = ""
    ) -> str:
        """Generate a proper BLUF intelligence brief using IC-standard format."""
        if not _check_budget():
            return "**AI budget exceeded.** Manual analysis required."

        signals_text = json.dumps(signals[:50], indent=2, default=str)

        prompt = f"""You are a senior all-source intelligence analyst. Produce a BLUF-format intelligence brief following IC standards.

Module: {module or 'cross-module'}
Focus: {focus or 'general threat landscape'}

Intelligence signals:
{signals_text}

Use this EXACT format:

## BOTTOM LINE UP FRONT
[1-2 sentences stating the key judgment. Be direct and specific.]

**Confidence Level:** [HIGH / MODERATE / LOW]
**Confidence Basis:** [1 sentence explaining why]

---

## EVIDENCE
[Bullet points of the most significant evidence from signals]

## ASSESSMENT
[2-3 paragraphs of analysis with analytic tradecraft notes]

## ALTERNATIVE ANALYSIS
[1 paragraph: Most credible alternative explanation and why it was assessed as less likely]

## IMPLICATIONS
[Bullet points: Consequences if this assessment is correct]

## INDICATORS TO WATCH
[Bullet points: Observable indicators that would confirm or change this assessment]

## INFORMATION GAPS
[Bullet points: What we don't know that we need to know]

---
**SOURCES:** [Count of signals analyzed, time window, modules contributing]"""

        try:
            client = self._get_client()
            response = client.messages.create(
                model=settings.ai_model,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}],
            )
            cost = (response.usage.input_tokens * 3 + response.usage.output_tokens * 15) / 1_000_000
            _record_cost(cost)
            return _text(response)
        except Exception:
            logger.exception("BLUF brief generation failed")
            return "**Error generating BLUF brief.** Check API key and budget."

    def get_daily_spend(self) -> float:
        return _daily_spend.get(_today_key(), 0.0)

    def get_budget_remaining(self) -> float:
        return max(0, settings.ai_daily_budget_usd - self.get_daily_spend())


# Singleton
ai_engine = AIEngine()
