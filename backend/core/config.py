from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Core
    # PostgreSQL (optional — default is SQLite)
    # Set DATABASE_URL=postgresql+asyncpg://user:pass@localhost/osiris for PostgreSQL
    database_url: str = "sqlite+aiosqlite:///./data/osiris.db"
    secret_key: str = ""
    debug: bool = False
    sql_echo: bool = False
    log_level: str = "info"

    # Claude AI
    anthropic_api_key: str = ""
    ai_daily_budget_usd: float = 5.0
    ai_model: str = "claude-sonnet-5-6"

    # News & OSINT
    newsapi_key: str = ""
    gdelt_enabled: bool = True
    rss_feeds: str = (
        "https://feeds.bbci.co.uk/news/world/rss.xml,"
        "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"
    )

    # Social Media
    twitter_bearer_token: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    telegram_api_id: str = ""
    telegram_api_hash: str = ""

    # Blockchain
    etherscan_api_key: str = ""
    blockchain_com_api_key: str = ""

    # Weather
    openweathermap_api_key: str = ""
    noaa_enabled: bool = True

    # Aviation
    opensky_username: str = ""
    opensky_password: str = ""
    faa_notam_enabled: bool = True

    # Economics
    fred_api_key: str = ""

    # Geospatial
    copernicus_username: str = ""
    copernicus_password: str = ""
    sentinel_hub_client_id: str = ""
    sentinel_hub_client_secret: str = ""

    # Maritime / AIS
    aishub_api_key: str = ""

    # AIS Stream (free real-time AIS)
    aisstream_api_key: str = ""

    # SDR
    rtl_sdr_enabled: bool = False
    rtl_sdr_device_index: int = 0
    rtl_sdr_sample_rate: int = 2_048_000

    # ─── External Integrations ────────────────────
    # MISP (Threat Intelligence Sharing)
    misp_url: str = ""
    misp_api_key: str = ""

    # OpenCTI (Cyber Threat Intelligence)
    opencti_url: str = ""
    opencti_api_key: str = ""

    # Shodan (Internet Device Search)
    shodan_api_key: str = ""

    # TheHive (Incident Response)
    thehive_url: str = ""
    thehive_api_key: str = ""

    # SpiderFoot (OSINT Automation)
    spiderfoot_url: str = ""
    spiderfoot_api_key: str = ""

    # GeoServer (Geospatial Tile Server)
    geoserver_url: str = ""
    geoserver_username: str = ""
    geoserver_password: str = ""
    geoserver_workspace: str = "osiris"

    # Metabase (Analytics Dashboard)
    metabase_url: str = ""
    metabase_username: str = ""
    metabase_password: str = ""

    # Webhooks (Alert Notifications)
    webhook_slack_url: str = ""
    webhook_discord_url: str = ""
    webhook_email_smtp: str = ""
    webhook_email_to: str = ""
    webhook_email_from: str = ""

    # Authentication
    # When true, every data route needs a token. Requires SECRET_KEY and ADMIN_PASSWORD.
    auth_enabled: bool = False
    admin_password: str = ""

    # Backup
    backup_enabled: bool = True
    backup_interval_hours: int = 6

    # Server
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    frontend_url: str = "http://localhost:3004"
    cors_origins: str = "http://localhost:3004"

    @property
    def rss_feed_list(self) -> list[str]:
        return [f.strip() for f in self.rss_feeds.split(",") if f.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
