"""Sigma Rules engine — parse & apply Sigma detection rules to OSIRIS signals.

Sigma is a generic signature format for SIEM systems. This engine loads Sigma YAML
rules and matches them against OSIRIS signals (primarily SIGINT intercepts and log data).
"""
from __future__ import annotations
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Try to import YAML — graceful fallback
try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False
    logger.warning("PyYAML not installed — Sigma rules will use JSON fallback")


class SigmaRule:
    """Parsed Sigma rule with matching logic."""

    def __init__(self, data: dict):
        self.title = data.get("title", "Untitled")
        self.id = data.get("id", "")
        self.status = data.get("status", "experimental")
        self.description = data.get("description", "")
        self.level = data.get("level", "medium")  # informational, low, medium, high, critical
        self.tags = data.get("tags", [])
        self.author = data.get("author", "")
        self.logsource = data.get("logsource", {})
        self.detection = data.get("detection", {})
        self.falsepositives = data.get("falsepositives", [])
        self._compiled_patterns: dict[str, list[re.Pattern]] = {}
        self._compile_detection()

    def _compile_detection(self):
        """Pre-compile detection patterns for fast matching."""
        for key, value in self.detection.items():
            if key == "condition":
                continue
            patterns = []
            if isinstance(value, dict):
                for field, field_val in value.items():
                    if isinstance(field_val, list):
                        for v in field_val:
                            patterns.append(self._to_pattern(str(v)))
                    elif isinstance(field_val, str):
                        patterns.append(self._to_pattern(field_val))
            elif isinstance(value, list):
                for v in value:
                    if isinstance(v, dict):
                        for fk, fv in v.items():
                            patterns.append(self._to_pattern(str(fv)))
                    else:
                        patterns.append(self._to_pattern(str(v)))
            self._compiled_patterns[key] = patterns

    @staticmethod
    def _to_pattern(s: str) -> re.Pattern:
        """Convert Sigma wildcard pattern to regex."""
        escaped = re.escape(s)
        escaped = escaped.replace(r"\*", ".*").replace(r"\?", ".")
        return re.compile(escaped, re.IGNORECASE)

    def matches(self, signal: dict) -> bool:
        """Check if a signal matches this Sigma rule's detection logic."""
        condition = self.detection.get("condition", "selection")
        searchable = _flatten_signal(signal)

        results = {}
        for key, patterns in self._compiled_patterns.items():
            matched = any(
                p.search(searchable)
                for p in patterns
            )
            results[key] = matched

        return _evaluate_condition(condition, results)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "level": self.level,
            "description": self.description,
            "tags": self.tags,
            "author": self.author,
            "logsource": self.logsource,
            "falsepositives": self.falsepositives,
        }


def _flatten_signal(signal: dict) -> str:
    """Flatten a signal dict into a searchable string."""
    parts = []
    for k, v in signal.items():
        if isinstance(v, dict):
            parts.append(_flatten_signal(v))
        elif isinstance(v, list):
            parts.extend(str(i) for i in v)
        else:
            parts.append(f"{k}={v}")
    return " ".join(parts)


def _evaluate_condition(condition: str, results: dict[str, bool]) -> bool:
    """Evaluate a Sigma condition expression against detection results."""
    if not results:
        return False
    cond = condition.strip().lower()

    # Handle simple conditions
    lowered = {k.lower(): v for k, v in results.items()}
    if cond in lowered:
        return lowered[cond]

    # Handle 'X and Y', 'X or Y', 'not X', '1 of X*', 'all of X*'
    if " and " in cond:
        return all(_evaluate_condition(part, results) for part in cond.split(" and "))
    if " or " in cond:
        return any(_evaluate_condition(part, results) for part in cond.split(" or "))
    if cond.startswith("not "):
        inner = cond[4:].strip()
        return not _evaluate_condition(inner, results)
    if cond.startswith("1 of "):
        pattern = cond[5:].replace("*", "")
        return any(v for k, v in results.items() if k.startswith(pattern))
    if cond.startswith("all of "):
        pattern = cond[7:].replace("*", "")
        matching = {k: v for k, v in results.items() if k.startswith(pattern)}
        return bool(matching) and all(matching.values())

    # A condition we cannot read never matches, so it cannot raise false alerts
    return False


class SigmaEngine:
    """Sigma rule management and matching engine."""

    def __init__(self):
        self.rules: list[SigmaRule] = []
        self._rules_dir = Path("data/sigma_rules")

    @property
    def available(self) -> bool:
        return True  # Always available — rules can be loaded dynamically

    @property
    def rule_count(self) -> int:
        return len(self.rules)

    def load_rules_from_dir(self, path: str | Path | None = None) -> int:
        """Load all Sigma YAML rules from a directory."""
        rules_dir = Path(path) if path else self._rules_dir
        if not rules_dir.exists():
            rules_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Created Sigma rules directory: %s", rules_dir)
            return 0

        loaded = 0
        for f in rules_dir.glob("*.yml"):
            try:
                self.load_rule_file(f)
                loaded += 1
            except Exception as e:
                logger.warning("Failed to load Sigma rule %s: %s", f.name, e)

        for f in rules_dir.glob("*.yaml"):
            try:
                self.load_rule_file(f)
                loaded += 1
            except Exception as e:
                logger.warning("Failed to load Sigma rule %s: %s", f.name, e)

        logger.info("Loaded %d Sigma rules from %s", loaded, rules_dir)
        return loaded

    def load_rule_file(self, path: Path):
        """Load a single Sigma YAML rule file."""
        if not YAML_AVAILABLE:
            logger.warning("Cannot load YAML rules — install PyYAML: pip install pyyaml")
            return
        with open(path) as f:
            data = yaml.safe_load(f)
        if data and isinstance(data, dict):
            rule = SigmaRule(data)
            self.rules.append(rule)

    def load_rule_from_dict(self, data: dict) -> SigmaRule:
        """Load a Sigma rule from a dictionary (for API-submitted rules)."""
        rule = SigmaRule(data)
        self.rules.append(rule)
        return rule

    def match_signal(self, signal: dict) -> list[SigmaRule]:
        """Check a signal against all loaded rules. Returns matching rules."""
        return [r for r in self.rules if r.matches(signal)]

    def scan_signals(self, signals: list[dict]) -> list[dict]:
        """Scan multiple signals against all rules. Returns matches."""
        results = []
        for sig in signals:
            matches = self.match_signal(sig)
            if matches:
                results.append({
                    "signal": sig,
                    "matched_rules": [r.to_dict() for r in matches],
                    "highest_level": max((r.level for r in matches), key=lambda l: ["informational", "low", "medium", "high", "critical"].index(l) if l in ["informational", "low", "medium", "high", "critical"] else 2),
                })
        return results

    def get_rules(self, level: str = "", tag: str = "") -> list[dict]:
        """List rules, optionally filtered by level or tag."""
        filtered = self.rules
        if level:
            filtered = [r for r in filtered if r.level == level]
        if tag:
            filtered = [r for r in filtered if tag in r.tags]
        return [r.to_dict() for r in filtered]

    def delete_rule(self, rule_id: str) -> bool:
        """Remove a rule by ID."""
        before = len(self.rules)
        self.rules = [r for r in self.rules if r.id != rule_id]
        return len(self.rules) < before


sigma_engine = SigmaEngine()
