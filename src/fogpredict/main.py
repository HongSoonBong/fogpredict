"""Application entry point with CLI subcommands."""

from __future__ import annotations

import asyncio
import subprocess
import sys

import typer

from fogpredict.config import load_strategies_yaml, settings
from fogpredict.data.schemas import init_db
from fogpredict.data.store import DataStore
from fogpredict.kis.auth import KISAuth
from fogpredict.kis.client import KISClient
from fogpredict.strategy.base import Strategy
from fogpredict.strategy.composite import CompositeStrategy
from fogpredict.strategy.ma_cross import MACrossStrategy
from fogpredict.strategy.rsi import RSIStrategy
from fogpredict.trading.engine import TradingEngine
from fogpredict.trading.order_manager import OrderManager
from fogpredict.trading.portfolio import PortfolioTracker
from fogpredict.trading.risk import RiskManager
from fogpredict.utils.logger import setup_logging, get_logger

app = typer.Typer(name="fogpredict", help="Korean stock trading automation system")
log = get_logger(__name__)


def _build_strategy() -> Strategy:
    """Build composite strategy from YAML config."""
    cfg = load_strategies_yaml()
    ma_cfg = cfg.get("ma_cross", {})
    rsi_cfg = cfg.get("rsi", {})
    comp_cfg = cfg.get("composite", {})

    ma = MACrossStrategy(
        short_window=ma_cfg.get("short_window", 5),
        long_window=ma_cfg.get("long_window", 20),
    )
    rsi = RSIStrategy(
        period=rsi_cfg.get("period", 14),
        overbought=rsi_cfg.get("overbought", 70),
        oversold=rsi_cfg.get("oversold", 30),
    )

    weights = comp_cfg.get("weights", {"ma_cross": 0.6, "rsi": 0.4})
    return CompositeStrategy(
        strategies=[(ma, weights.get("ma_cross", 0.6)), (rsi, weights.get("rsi", 0.4))],
        threshold=comp_cfg.get("threshold", 0.5),
    )


async def _run_trading() -> None:
    """Initialize and run the trading system."""
    setup_logging(settings.log_level)
    db_path = str(settings.db_full_path)
    await init_db(db_path)

    auth = KISAuth(
        settings.kis_app_key,
        settings.kis_app_secret,
        is_paper=settings.kis_is_paper,
    )
    client = KISClient(auth, is_paper=settings.kis_is_paper)
    store = DataStore(db_path)
    strategy = _build_strategy()
    risk = RiskManager()
    order_mgr = OrderManager(client, store)

    from fogpredict.config import load_settings_yaml
    settings_yaml = load_settings_yaml()
    tickers = settings_yaml.get("tickers", ["005930"])
    interval = settings_yaml.get("scheduler", {}).get("trade_interval_seconds", 60)

    engine = TradingEngine(
        client=client,
        store=store,
        strategy=strategy,
        risk=risk,
        order_mgr=order_mgr,
        tickers=tickers,
        interval=interval,
    )

    portfolio = PortfolioTracker(client, store, settings.kis_account_no)

    # Set up scheduler
    from fogpredict.scheduler.jobs import create_scheduler
    from fogpredict.data.collector import DataCollector

    collector = DataCollector(client, store)

    async def data_refresh():
        from fogpredict.utils.helpers import format_date, now_kst
        from datetime import timedelta
        start = format_date(now_kst() - timedelta(days=60))
        await collector.fetch_all(tickers, start)

    scheduler = create_scheduler(
        engine_tick=engine.tick,
        portfolio_snapshot=portfolio.snapshot,
        token_refresh=auth.get_token,
        data_refresh=data_refresh,
    )

    mode = "PAPER" if settings.kis_is_paper else "REAL"
    log.info(f"Starting FogPredict ({mode} mode)", tickers=tickers)
    scheduler.start()

    try:
        await asyncio.Event().wait()  # Run forever
    except (KeyboardInterrupt, SystemExit):
        log.info("Shutting down...")
        scheduler.shutdown()
        engine.stop()
        await client.close()


@app.command()
def run() -> None:
    """Start the trading system."""
    asyncio.run(_run_trading())


@app.command()
def backfill(
    days: int = typer.Option(60, help="Number of days to backfill"),
) -> None:
    """Backfill historical market data."""

    async def _backfill():
        setup_logging(settings.log_level)
        db_path = str(settings.db_full_path)
        await init_db(db_path)

        auth = KISAuth(
            settings.kis_app_key, settings.kis_app_secret, is_paper=settings.kis_is_paper
        )
        client = KISClient(auth, is_paper=settings.kis_is_paper)
        store = DataStore(db_path)
        collector = DataCollector(client, store)

        from fogpredict.utils.helpers import format_date, now_kst
        from datetime import timedelta
        start = format_date(now_kst() - timedelta(days=days))

        from fogpredict.config import load_settings_yaml
        tickers = load_settings_yaml().get("tickers", ["005930"])

        results = await collector.fetch_all(tickers, start)
        for ticker, count in results.items():
            typer.echo(f"  {ticker}: {count} records")

        await client.close()
        typer.echo("Backfill complete!")

    asyncio.run(_backfill())


@app.command()
def dashboard() -> None:
    """Launch the Streamlit monitoring dashboard."""
    import fogpredict.dashboard.app as dash_module
    module_path = dash_module.__file__
    subprocess.run([sys.executable, "-m", "streamlit", "run", module_path])


@app.command()
def init() -> None:
    """Initialize the database."""

    async def _init():
        setup_logging(settings.log_level)
        db_path = str(settings.db_full_path)
        await init_db(db_path)
        typer.echo(f"Database initialized: {db_path}")

    asyncio.run(_init())


if __name__ == "__main__":
    app()
