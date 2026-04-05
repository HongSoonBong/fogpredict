"""APScheduler job definitions for periodic tasks."""

from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


def create_scheduler(
    engine_tick,
    portfolio_snapshot,
    token_refresh,
    data_refresh,
    timezone: str = "Asia/Seoul",
) -> AsyncIOScheduler:
    """Create and configure the APScheduler instance.

    Args:
        engine_tick: Coroutine for one trading iteration.
        portfolio_snapshot: Coroutine to save portfolio snapshot.
        token_refresh: Coroutine to refresh the OAuth token.
        data_refresh: Coroutine to refresh market data.
        timezone: Scheduler timezone (default: Asia/Seoul).
    """
    scheduler = AsyncIOScheduler(timezone=timezone)

    # Trading loop: every 60s during market hours (09:00-15:30 KST, Mon-Fri)
    scheduler.add_job(
        engine_tick,
        "cron",
        day_of_week="mon-fri",
        hour="9-15",
        minute="*",
        second="0",
        id="trading_tick",
        name="Trading tick",
        max_instances=1,
    )

    # Pre-market data refresh at 08:30 KST
    scheduler.add_job(
        data_refresh,
        "cron",
        day_of_week="mon-fri",
        hour=8,
        minute=30,
        id="data_refresh",
        name="Pre-market data refresh",
    )

    # End-of-day portfolio snapshot at 16:00 KST
    scheduler.add_job(
        portfolio_snapshot,
        "cron",
        day_of_week="mon-fri",
        hour=16,
        minute=0,
        id="portfolio_snapshot",
        name="EOD portfolio snapshot",
    )

    # Token refresh every 12 hours
    scheduler.add_job(
        token_refresh,
        "interval",
        hours=12,
        id="token_refresh",
        name="OAuth token refresh",
    )

    log.info("Scheduler configured with 4 jobs")
    return scheduler
