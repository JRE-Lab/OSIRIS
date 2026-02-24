"""Webhook notifications for OSIRIS alerts — Slack, Discord, Email."""
from __future__ import annotations

import json
import logging
import smtplib
from email.mime.text import MIMEText

import httpx

from backend.core.config import settings

logger = logging.getLogger(__name__)

async def send_slack(message: str, color: str = "#ef4444"):
    """Send alert to Slack webhook."""
    if not settings.webhook_slack_url:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(settings.webhook_slack_url, json={
                "attachments": [{"color": color, "text": message, "footer": "OSIRIS Intelligence Platform"}]
            })
    except Exception:
        logger.debug("Slack webhook failed")

async def send_discord(message: str, color: int = 0xEF4444):
    """Send alert to Discord webhook."""
    if not settings.webhook_discord_url:
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(settings.webhook_discord_url, json={
                "embeds": [{"description": message, "color": color, "footer": {"text": "OSIRIS Intelligence Platform"}}]
            })
    except Exception:
        logger.debug("Discord webhook failed")

def send_email(subject: str, body: str):
    """Send alert via email (SMTP)."""
    if not all([settings.webhook_email_smtp, settings.webhook_email_to, settings.webhook_email_from]):
        return
    try:
        msg = MIMEText(body)
        msg["Subject"] = f"[OSIRIS ALERT] {subject}"
        msg["From"] = settings.webhook_email_from
        msg["To"] = settings.webhook_email_to
        smtp_parts = settings.webhook_email_smtp.split(":")
        host = smtp_parts[0]
        port = int(smtp_parts[1]) if len(smtp_parts) > 1 else 587
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.send_message(msg)
    except Exception:
        logger.debug("Email notification failed")

async def notify_alert(alert: dict):
    """Send alert notification to all configured channels."""
    tier = alert.get("risk_tier", "medium")
    score = alert.get("risk_score", 0)
    module = alert.get("module", "unknown")
    desc = alert.get("description", "Alert triggered")

    message = f"**{tier.upper()} Alert** (Score: {score})\n**Module:** {module}\n{desc}"

    color_map = {"critical": "#dc2626", "high": "#ef4444", "medium": "#f97316", "low": "#eab308"}
    discord_color_map = {"critical": 0xDC2626, "high": 0xEF4444, "medium": 0xF97316, "low": 0xEAB308}

    await send_slack(message, color_map.get(tier, "#ef4444"))
    await send_discord(message, discord_color_map.get(tier, 0xEF4444))

    if tier in ("critical", "high"):
        send_email(f"{tier.upper()}: {module}", f"{desc}\n\nRisk Score: {score}\nModule: {module}")
