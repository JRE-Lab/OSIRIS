"""YARA pattern matching engine for OSIRIS signals.

Applies YARA rules to signal text/binary data for threat detection.
Supports loading rules from files or API-submitted rule strings.
"""
from __future__ import annotations
import logging
import hashlib
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Try to import yara — graceful fallback to regex-based matching
try:
    import yara as yara_lib
    YARA_AVAILABLE = True
except ImportError:
    yara_lib = None
    YARA_AVAILABLE = False
    logger.warning("yara-python not installed — using regex fallback. Install: pip install yara-python")

import re


class YaraRuleFallback:
    """Simple regex-based YARA rule fallback when yara-python not installed."""

    def __init__(self, name: str, patterns: list[str], meta: dict | None = None):
        self.name = name
        self.meta = meta or {}
        self._patterns = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in patterns]

    def match_text(self, text: str) -> bool:
        return any(p.search(text) for p in self._patterns)


class YaraEngine:
    """YARA rule management and scanning engine."""

    def __init__(self):
        self._compiled_rules = None  # yara.Rules object
        self._rule_sources: dict[str, str] = {}  # namespace -> rule_source
        self._fallback_rules: list[YaraRuleFallback] = []
        self._rules_dir = Path("data/yara_rules")

    @property
    def available(self) -> bool:
        return True  # Always available (regex fallback)

    @property
    def native_yara(self) -> bool:
        return YARA_AVAILABLE

    @property
    def rule_count(self) -> int:
        if YARA_AVAILABLE:
            return len(self._rule_sources)
        return len(self._fallback_rules)

    def load_rules_from_dir(self, path: str | Path | None = None) -> int:
        """Load all .yar/.yara files from a directory."""
        rules_dir = Path(path) if path else self._rules_dir
        if not rules_dir.exists():
            rules_dir.mkdir(parents=True, exist_ok=True)
            logger.info("Created YARA rules directory: %s", rules_dir)
            return 0

        loaded = 0
        for ext in ("*.yar", "*.yara"):
            for f in rules_dir.glob(ext):
                try:
                    self.load_rule_file(f)
                    loaded += 1
                except Exception as e:
                    logger.warning("Failed to load YARA rule %s: %s", f.name, e)

        if YARA_AVAILABLE and self._rule_sources:
            self._recompile()
        logger.info("Loaded %d YARA rules from %s (native=%s)", loaded, rules_dir, YARA_AVAILABLE)
        return loaded

    def load_rule_file(self, path: Path):
        """Load a single YARA rule file."""
        source = path.read_text(encoding="utf-8", errors="replace")
        namespace = path.stem

        if YARA_AVAILABLE:
            self._rule_sources[namespace] = source
        else:
            self._load_fallback(namespace, source)

    def load_rule_string(self, name: str, source: str):
        """Load a YARA rule from a string (API-submitted)."""
        if YARA_AVAILABLE:
            # Validate by compiling
            try:
                yara_lib.compile(source=source)
            except yara_lib.SyntaxError as e:
                raise ValueError(f"YARA syntax error: {e}") from e
            self._rule_sources[name] = source
            self._recompile()
        else:
            self._load_fallback(name, source)

    def _load_fallback(self, name: str, source: str):
        """Parse YARA source into regex fallback patterns."""
        # Extract string patterns from YARA source
        patterns = []
        in_strings = False
        for line in source.splitlines():
            stripped = line.strip()
            if stripped == "strings:":
                in_strings = True
                continue
            if stripped == "condition:":
                in_strings = False
                continue
            if in_strings and "=" in stripped:
                # Parse: $name = "pattern" or $name = /regex/
                _, _, val = stripped.partition("=")
                val = val.strip()
                if val.startswith('"') and val.endswith('"'):
                    patterns.append(re.escape(val.strip('"')))
                elif val.startswith("/") and "/" in val[1:]:
                    regex = val[1:val.rindex("/")]
                    patterns.append(regex)

        if patterns:
            self._fallback_rules.append(YaraRuleFallback(name, patterns))

    def _recompile(self):
        """Recompile all rules into a single YARA Rules object."""
        if not YARA_AVAILABLE or not self._rule_sources:
            return
        try:
            self._compiled_rules = yara_lib.compile(sources=self._rule_sources)
        except Exception as e:
            logger.error("YARA compilation failed: %s", e)
            self._compiled_rules = None

    def scan_text(self, text: str) -> list[dict]:
        """Scan text against all loaded YARA rules. Returns matches."""
        if not text:
            return []

        if YARA_AVAILABLE and self._compiled_rules:
            try:
                matches = self._compiled_rules.match(data=text.encode("utf-8", errors="replace"))
                return [
                    {
                        "rule": m.rule,
                        "namespace": m.namespace,
                        "tags": list(m.tags),
                        "meta": dict(m.meta) if m.meta else {},
                        "strings": [
                            {"offset": s[0], "identifier": s[1], "data": s[2].decode("utf-8", errors="replace")[:100]}
                            for s in m.strings[:20]  # Limit string matches
                        ] if hasattr(m, "strings") else [],
                    }
                    for m in matches
                ]
            except Exception as e:
                logger.error("YARA scan error: %s", e)
                return []
        else:
            # Regex fallback
            results = []
            for rule in self._fallback_rules:
                if rule.match_text(text):
                    results.append({
                        "rule": rule.name,
                        "namespace": "fallback",
                        "tags": [],
                        "meta": rule.meta,
                        "strings": [],
                    })
            return results

    def scan_signal(self, signal: dict) -> list[dict]:
        """Scan an OSIRIS signal dict — extracts text from summary + raw_data."""
        text_parts = [
            signal.get("summary", ""),
            signal.get("category", ""),
            signal.get("location", ""),
        ]
        raw = signal.get("raw_data", {})
        if isinstance(raw, dict):
            for v in raw.values():
                text_parts.append(str(v))
        elif isinstance(raw, str):
            text_parts.append(raw)

        combined = "\n".join(t for t in text_parts if t)
        matches = self.scan_text(combined)
        if matches:
            for m in matches:
                m["signal_id"] = signal.get("id")
                m["signal_module"] = signal.get("module")
        return matches

    def scan_signals(self, signals: list[dict]) -> list[dict]:
        """Scan multiple signals. Returns only those with matches."""
        results = []
        for sig in signals:
            matches = self.scan_signal(sig)
            if matches:
                results.append({
                    "signal": sig,
                    "yara_matches": matches,
                })
        return results

    def get_rules(self) -> list[dict]:
        """List all loaded rules."""
        if YARA_AVAILABLE:
            return [
                {"name": name, "source_hash": hashlib.sha256(src.encode()).hexdigest()[:12], "native": True}
                for name, src in self._rule_sources.items()
            ]
        return [
            {"name": r.name, "pattern_count": len(r._patterns), "native": False}
            for r in self._fallback_rules
        ]

    def delete_rule(self, name: str) -> bool:
        """Remove a rule by name."""
        if YARA_AVAILABLE:
            if name in self._rule_sources:
                del self._rule_sources[name]
                self._recompile()
                return True
        else:
            before = len(self._fallback_rules)
            self._fallback_rules = [r for r in self._fallback_rules if r.name != name]
            return len(self._fallback_rules) < before
        return False


yara_engine = YaraEngine()
