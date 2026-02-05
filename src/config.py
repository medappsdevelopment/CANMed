"""Central configuration loaded from environment / .env file."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Cycle
    active_cycle_label: str = "2026\u20132027"

    # Crawler
    max_pages_per_school: int = 25
    request_timeout: int = 30
    rate_limit_per_domain: float = 1.0  # seconds between requests to the same domain
    crawl_depth_limit: int = 3
    user_agent: str = (
        "CanadaPremedHub/0.1 (+https://canadapremedhub.com; admissions-research-bot)"
    )

    # Database
    database_url: str = "sqlite:///canmed.db"

    # Scheduler
    crawl_interval_hours: int = 72

    # Logging
    log_level: str = "INFO"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
