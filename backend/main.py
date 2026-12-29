from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from starlette.middleware.base import BaseHTTPMiddleware

from backend.core.auth import _verify_token, check_auth_config, get_current_user
from backend.core.config import settings
from backend.core.database import init_db
from backend.core.event_bus import event_bus
from backend.core.rate_limit import rate_limit_middleware
from backend.core.webhooks import notify_alert
from backend.core.backup import create_backup
from backend.core.audit import log_action
from backend.api.websocket import ws_manager
from backend.api.routes import dashboard, entities, signals, alerts, reports, modules, integrations
from backend.api.routes import auth as auth_routes
from backend.api.routes import admin as admin_routes
from backend.feeds.manager import feed_manager
from backend.feeds.rss_feed import RSSFeed
from backend.feeds.gdelt_feed import GDELTFeed
from backend.feeds.ais_feed import AISFeed
from backend.feeds.opensky_feed import OpenSkyFeed
from backend.feeds.coingecko_feed import CoinGeckoFeed
from backend.feeds.newsapi_feed import NewsAPIFeed
from backend.feeds.faa_feed import FAAFlightFeed
from backend.feeds.reddit_feed import RedditFeed
from backend.feeds.twitter_feed import TwitterFeed
from backend.feeds.ofac_feed import OFACFeed
from backend.feeds.telegram_feed import TelegramFeed
from backend.feeds.sentinel_feed import SentinelFeed
from backend.feeds.sdr_stream import sdr_stream
from backend.core.translator import detect_and_translate, analyze_sentiment
from backend.integrations.sigma_engine import sigma_engine
from backend.integrations.yara_engine import yara_engine

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("osiris")


# ──────────────────────────────────────────────
# Wire event bus → WebSocket push
# ──────────────────────────────────────────────

async def _push_signals_to_ws(data: dict):
    await ws_manager.broadcast("signals", {
        "type": "signals.batch",
        "feed": data.get("feed"),
        "count": data.get("count"),
    })
    await ws_manager.broadcast("dashboard", {
        "type": "stats.update",
        "feed": data.get("feed"),
        "new_signals": data.get("count"),
    })


async def _push_alert_to_ws(data: dict):
    await ws_manager.broadcast("alerts", {"type": "alert.new", **data})
    await ws_manager.broadcast("dashboard", {"type": "alert.new", **data})
    # Send webhook notifications for high-severity alerts
    try:
        await notify_alert(data)
    except Exception:
        pass


# ──────────────────────────────────────────────
# App lifecycle
# ──────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("OSIRIS v1.4.0 starting...")
    check_auth_config()
    await init_db()
    logger.info("Database initialized")

    # Register event handlers
    event_bus.subscribe("signals.batch", _push_signals_to_ws)
    event_bus.subscribe("alert.triggered", _push_alert_to_ws)

    # Register all feeds
    feed_manager.register(RSSFeed())
    if settings.gdelt_enabled:
        feed_manager.register(GDELTFeed())
    feed_manager.register(AISFeed())
    feed_manager.register(OpenSkyFeed())
    feed_manager.register(CoinGeckoFeed())
    if settings.newsapi_key:
        feed_manager.register(NewsAPIFeed())
    feed_manager.register(FAAFlightFeed())
    feed_manager.register(RedditFeed())
    if settings.twitter_bearer_token:
        feed_manager.register(TwitterFeed())
    feed_manager.register(OFACFeed())
    if settings.telegram_api_id and settings.telegram_api_hash:
        feed_manager.register(TelegramFeed())
    feed_manager.register(SentinelFeed())

    await feed_manager.start()
    logger.info("Feed manager started with %d feeds", len(feed_manager._feeds))

    # Schedule periodic backups
    if settings.backup_enabled:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        backup_scheduler = AsyncIOScheduler()
        backup_scheduler.add_job(lambda: create_backup(), "interval", hours=settings.backup_interval_hours, id="backup")
        backup_scheduler.start()
        create_backup()  # Initial backup on startup
        logger.info("Backup scheduler started (every %dh)", settings.backup_interval_hours)

    # Run all feeds immediately so dashboard has data on first load
    async def _initial_fetch():
        await asyncio.sleep(2)  # Let server finish startup
        for name in list(feed_manager._feeds.keys()):
            try:
                await feed_manager._run_feed(name)
                logger.info("Initial fetch complete: %s", name)
            except Exception as e:
                logger.warning("Initial fetch failed for %s: %s", name, e)

    asyncio.create_task(_initial_fetch())

    # Load Sigma & YARA rules from data directories
    try:
        sigma_count = sigma_engine.load_rules_from_dir()
        logger.info("Loaded %d Sigma rules", sigma_count)
    except Exception as e:
        logger.warning("Sigma rule loading failed: %s", e)
    try:
        yara_count = yara_engine.load_rules_from_dir()
        logger.info("Loaded %d YARA rules", yara_count)
    except Exception as e:
        logger.warning("YARA rule loading failed: %s", e)

    logger.info("OSIRIS ready — http://%s:%d", settings.backend_host, settings.backend_port)
    yield

    # Shutdown
    await feed_manager.stop()
    logger.info("OSIRIS shutdown complete")


# ──────────────────────────────────────────────
# FastAPI App
# ──────────────────────────────────────────────

app = FastAPI(
    title="OSIRIS",
    description="Operational Signal Integration, Reporting & Intelligence Synthesis",
    version="1.4.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting
app.add_middleware(BaseHTTPMiddleware, dispatch=rate_limit_middleware)

# Every data route needs a token when AUTH_ENABLED=true. Sign-in and health stay open.
protected = [Depends(get_current_user)]


def websocket_allowed(websocket: WebSocket) -> bool:
    return not settings.auth_enabled or _verify_token(websocket.query_params.get("token", "")) is not None


# REST Routes
app.include_router(dashboard.router, prefix="/api", dependencies=protected)
app.include_router(entities.router, prefix="/api", dependencies=protected)
app.include_router(signals.router, prefix="/api", dependencies=protected)
app.include_router(alerts.router, prefix="/api", dependencies=protected)
app.include_router(reports.router, prefix="/api", dependencies=protected)
app.include_router(modules.router, prefix="/api", dependencies=protected)
app.include_router(auth_routes.router, prefix="/api")
app.include_router(admin_routes.router, prefix="/api")
app.include_router(integrations.router, prefix="/api", dependencies=protected)


# ──────────────────────────────────────────────
# WebSocket Endpoints
# ──────────────────────────────────────────────

# The general channel route is registered at the end so it does not hide /ws/sdr.

# ──────────────────────────────────────────────
# Health & Feed Routes
# ──────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "version": "1.4.0",
        "feeds": {name: s.status for name, s in feed_manager.get_all_status().items()},
        "websocket_connections": ws_manager.get_connection_count(),
    }


@app.get("/api/feeds/status", dependencies=protected)
async def feeds_status():
    return {name: s.model_dump() for name, s in feed_manager.get_all_status().items()}


@app.post("/api/feeds/{feed_name}/toggle", dependencies=protected)
async def toggle_feed(feed_name: str, enabled: bool = True):
    success = feed_manager.toggle_feed(feed_name, enabled)
    if not success:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Feed '{feed_name}' not found")
    return {"feed": feed_name, "enabled": enabled}


# ──────────────────────────────────────────────
# SDR WebSocket & Control
# ──────────────────────────────────────────────

@app.websocket("/ws/sdr")
async def sdr_websocket(websocket: WebSocket):
    if not websocket_allowed(websocket):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    queue = sdr_stream.subscribe()
    try:
        # Start SDR if not running
        if not sdr_stream.active:
            await sdr_stream.start()
        while True:
            data = await queue.get()
            await websocket.send_json(data)
    except Exception:
        pass
    finally:
        sdr_stream.unsubscribe(queue)


@app.post("/api/sdr/start", dependencies=protected)
async def start_sdr(center_freq: int = 100_000_000, sample_rate: int = 2_048_000):
    await sdr_stream.start(center_freq, sample_rate)
    return {"status": "started", "center_freq": center_freq}


@app.post("/api/sdr/stop", dependencies=protected)
async def stop_sdr():
    await sdr_stream.stop()
    return {"status": "stopped"}


@app.post("/api/sdr/frequency", dependencies=protected)
async def set_sdr_frequency(freq: int):
    await sdr_stream.set_frequency(freq)
    return {"center_freq": freq}


@app.get("/api/sdr/status", dependencies=protected)
async def sdr_status():
    return {"active": sdr_stream.active, "center_freq": sdr_stream._center_freq, "sample_rate": sdr_stream._sample_rate}


# ──────────────────────────────────────────────
# Translation & Sentiment Analysis
# ──────────────────────────────────────────────

@app.post("/api/translate", dependencies=protected)
async def translate_text(text: str = ""):
    return await detect_and_translate(text)


@app.post("/api/analyze-sentiment", dependencies=protected)
async def sentiment_analysis(text: str = ""):
    return await analyze_sentiment(text)


@app.websocket("/ws/{channel}")
async def websocket_endpoint(websocket: WebSocket, channel: str):
    if not websocket_allowed(websocket):
        await websocket.close(code=1008)
        return
    await ws_manager.connect(websocket, channel)
    try:
        while True:
            # Keep connection alive, handle client messages
            data = await websocket.receive_text()
            # Client can send ping/subscribe messages
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, channel)


# ──────────────────────────────────────────────
# CLI entry point
# ──────────────────────────────────────────────

def cli():
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    cli()
