"""Counterintelligence / Insider Threat detection module.

Ported from counterintelligence-insider-threat-detection-lab.
Implements 7 rule-based detection algorithms for insider threats:
  1. Repeated failed logins
  2. Off-hours access
  3. High-volume file access
  4. Clearance violations
  5. Unapproved asset access
  6. Large data transfers
  7. USB exfiltration correlation
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ClearanceLevel(str, Enum):
    UNCLASSIFIED = "Unclassified"
    CONFIDENTIAL = "Confidential"
    SECRET = "Secret"
    TOP_SECRET = "Top Secret"


CLEARANCE_RANK = {
    ClearanceLevel.UNCLASSIFIED: 0,
    ClearanceLevel.CONFIDENTIAL: 1,
    ClearanceLevel.SECRET: 2,
    ClearanceLevel.TOP_SECRET: 3,
}


class AlertType(str, Enum):
    FAILED_LOGINS = "repeated_failed_logins"
    OFF_HOURS = "off_hours_access"
    HIGH_VOLUME = "high_volume_file_access"
    CLEARANCE_VIOLATION = "clearance_violation"
    UNAPPROVED_ACCESS = "unapproved_access"
    LARGE_TRANSFER = "large_data_transfer"
    USB_EXFILTRATION = "usb_exfiltration"


@dataclass
class DetectionConfig:
    """Configurable detection thresholds."""
    off_hours_start: int = 20          # 8 PM
    off_hours_end: int = 6             # 6 AM
    failed_login_threshold: int = 5
    failed_login_window_minutes: int = 60
    daily_file_access_threshold: int = 25
    large_transfer_bytes: int = 50_000_000  # 50 MB
    usb_exfil_window_minutes: int = 60


@dataclass
class InsiderThreatAlert:
    """A detected insider threat alert."""
    alert_type: AlertType
    user_id: str
    timestamp: str
    details: str
    severity: int = 3         # 1-5
    risk_score: float = 50.0  # 0-100


# Severity mapping per alert type
ALERT_SEVERITY: dict[AlertType, int] = {
    AlertType.FAILED_LOGINS: 2,
    AlertType.OFF_HOURS: 2,
    AlertType.HIGH_VOLUME: 3,
    AlertType.CLEARANCE_VIOLATION: 5,
    AlertType.UNAPPROVED_ACCESS: 4,
    AlertType.LARGE_TRANSFER: 4,
    AlertType.USB_EXFILTRATION: 5,
}

ALERT_RISK_SCORE: dict[AlertType, float] = {
    AlertType.FAILED_LOGINS: 30.0,
    AlertType.OFF_HOURS: 25.0,
    AlertType.HIGH_VOLUME: 50.0,
    AlertType.CLEARANCE_VIOLATION: 90.0,
    AlertType.UNAPPROVED_ACCESS: 70.0,
    AlertType.LARGE_TRANSFER: 65.0,
    AlertType.USB_EXFILTRATION: 95.0,
}


@dataclass
class DetectionState:
    """Tracks sliding-window state across events for a detection session."""
    failed_logins: dict[str, deque] = field(default_factory=lambda: defaultdict(deque))
    daily_file_access: dict[str, dict[str, int]] = field(
        default_factory=lambda: defaultdict(lambda: defaultdict(int))
    )
    usb_events: dict[str, deque] = field(default_factory=lambda: defaultdict(deque))


def detect_anomalies(
    events: list[dict[str, Any]],
    personnel: dict[str, dict],
    assets: dict[str, dict],
    approvals: dict[str, set[str]],
    config: DetectionConfig | None = None,
) -> list[InsiderThreatAlert]:
    """Run all 7 detection rules on a batch of access events.

    Parameters
    ----------
    events:
        List of access event dicts with: timestamp, user_id, event_type,
        status, asset_id (optional), bytes_out (optional)
    personnel:
        Mapping of user_id → {name, department, clearance}
    assets:
        Mapping of asset_id → {path, required_clearance}
    approvals:
        Mapping of user_id → set of approved asset_ids
    config:
        Detection thresholds (uses defaults if None)
    """
    if config is None:
        config = DetectionConfig()

    alerts: list[InsiderThreatAlert] = []
    state = DetectionState()

    for event in events:
        ts_str = event.get("timestamp", "")
        try:
            timestamp = datetime.fromisoformat(ts_str).astimezone(timezone.utc)
        except (ValueError, TypeError):
            continue

        user_id = event.get("user_id", "")
        event_type = event.get("event_type", "")
        status = event.get("status", "")

        # Rule 1: Repeated failed logins
        if event_type == "login" and status == "failed":
            window = config.failed_login_window_minutes
            state.failed_logins[user_id].append(timestamp)
            while (
                state.failed_logins[user_id]
                and (timestamp - state.failed_logins[user_id][0]).total_seconds() > window * 60
            ):
                state.failed_logins[user_id].popleft()
            if len(state.failed_logins[user_id]) >= config.failed_login_threshold:
                alerts.append(InsiderThreatAlert(
                    alert_type=AlertType.FAILED_LOGINS,
                    user_id=user_id,
                    timestamp=ts_str,
                    details=f"{len(state.failed_logins[user_id])} failed logins in {window} min",
                    severity=ALERT_SEVERITY[AlertType.FAILED_LOGINS],
                    risk_score=ALERT_RISK_SCORE[AlertType.FAILED_LOGINS],
                ))

        # Rule 2: Off-hours login
        if event_type == "login" and status == "success":
            hour = timestamp.hour
            if hour >= config.off_hours_start or hour < config.off_hours_end:
                alerts.append(InsiderThreatAlert(
                    alert_type=AlertType.OFF_HOURS,
                    user_id=user_id,
                    timestamp=ts_str,
                    details=f"Login at {hour:02d}:{timestamp.minute:02d} UTC",
                    severity=ALERT_SEVERITY[AlertType.OFF_HOURS],
                    risk_score=ALERT_RISK_SCORE[AlertType.OFF_HOURS],
                ))

        # Rules 3-6: File access checks
        if event_type == "file_access":
            date_key = timestamp.date().isoformat()

            # Rule 3: High-volume file access
            state.daily_file_access[user_id][date_key] += 1
            if state.daily_file_access[user_id][date_key] > config.daily_file_access_threshold:
                alerts.append(InsiderThreatAlert(
                    alert_type=AlertType.HIGH_VOLUME,
                    user_id=user_id,
                    timestamp=ts_str,
                    details=f"{state.daily_file_access[user_id][date_key]} file accesses on {date_key}",
                    severity=ALERT_SEVERITY[AlertType.HIGH_VOLUME],
                    risk_score=ALERT_RISK_SCORE[AlertType.HIGH_VOLUME],
                ))

            asset_id = event.get("asset_id", "")
            asset = assets.get(asset_id, {})
            user = personnel.get(user_id, {})

            if asset and user:
                user_clearance = CLEARANCE_RANK.get(
                    ClearanceLevel(user.get("clearance", "Unclassified")), 0
                )
                asset_clearance = CLEARANCE_RANK.get(
                    ClearanceLevel(asset.get("required_clearance", "Unclassified")), 0
                )

                # Rule 4: Clearance violation
                if user_clearance < asset_clearance:
                    alerts.append(InsiderThreatAlert(
                        alert_type=AlertType.CLEARANCE_VIOLATION,
                        user_id=user_id,
                        timestamp=ts_str,
                        details=f"Accessed {asset.get('path', asset_id)} requiring {asset.get('required_clearance')}",
                        severity=ALERT_SEVERITY[AlertType.CLEARANCE_VIOLATION],
                        risk_score=ALERT_RISK_SCORE[AlertType.CLEARANCE_VIOLATION],
                    ))

                # Rule 5: Unapproved access
                if asset_id and asset_id not in approvals.get(user_id, set()):
                    alerts.append(InsiderThreatAlert(
                        alert_type=AlertType.UNAPPROVED_ACCESS,
                        user_id=user_id,
                        timestamp=ts_str,
                        details=f"No approved request for {asset.get('path', asset_id)}",
                        severity=ALERT_SEVERITY[AlertType.UNAPPROVED_ACCESS],
                        risk_score=ALERT_RISK_SCORE[AlertType.UNAPPROVED_ACCESS],
                    ))

            # Rule 6: Large data transfer
            bytes_out = int(event.get("bytes_out", 0) or 0)
            if bytes_out >= config.large_transfer_bytes:
                alerts.append(InsiderThreatAlert(
                    alert_type=AlertType.LARGE_TRANSFER,
                    user_id=user_id,
                    timestamp=ts_str,
                    details=f"{bytes_out:,} bytes from {event.get('asset_path', asset_id)}",
                    severity=ALERT_SEVERITY[AlertType.LARGE_TRANSFER],
                    risk_score=ALERT_RISK_SCORE[AlertType.LARGE_TRANSFER],
                ))

        # Rule 7: USB exfiltration (USB insert + file access correlation)
        if event_type == "usb_insert":
            state.usb_events[user_id].append(timestamp)
            window = config.usb_exfil_window_minutes
            while (
                state.usb_events[user_id]
                and (timestamp - state.usb_events[user_id][0]).total_seconds() > window * 60
            ):
                state.usb_events[user_id].popleft()

        if event_type == "file_access" and int(event.get("bytes_out", 0) or 0) > 0:
            window = config.usb_exfil_window_minutes
            for usb_time in state.usb_events.get(user_id, deque()):
                if 0 <= (timestamp - usb_time).total_seconds() <= window * 60:
                    alerts.append(InsiderThreatAlert(
                        alert_type=AlertType.USB_EXFILTRATION,
                        user_id=user_id,
                        timestamp=ts_str,
                        details="File transfer within USB insert window",
                        severity=ALERT_SEVERITY[AlertType.USB_EXFILTRATION],
                        risk_score=ALERT_RISK_SCORE[AlertType.USB_EXFILTRATION],
                    ))
                    break

    return alerts


def compute_user_risk_score(alerts: list[InsiderThreatAlert], user_id: str) -> float:
    """Compute composite insider threat risk score (0-100) for a user."""
    user_alerts = [a for a in alerts if a.user_id == user_id]
    if not user_alerts:
        return 0.0

    # Weighted sum with diminishing returns
    total = 0.0
    for i, alert in enumerate(sorted(user_alerts, key=lambda a: a.risk_score, reverse=True)):
        decay = 0.8 ** i  # Each subsequent alert contributes less
        total += alert.risk_score * decay

    return min(100.0, total)
