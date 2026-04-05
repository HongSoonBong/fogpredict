"""KIS Open API WebSocket client for real-time market data."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

import websockets

from fogpredict.kis import endpoints
from fogpredict.kis.auth import KISAuth
from fogpredict.kis.models import RealtimeQuote
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class KISWebSocket:
    """Real-time price stream via KIS WebSocket API."""

    def __init__(self, auth: KISAuth, *, is_paper: bool = True) -> None:
        self._auth = auth
        self.is_paper = is_paper
        self._ws_url = endpoints.get_ws_url(is_paper)
        self._ws = None
        self._subscriptions: set[str] = set()

    async def connect(self) -> None:
        """Establish WebSocket connection."""
        approval_key = await self._auth.get_approval_key()
        self._approval_key = approval_key
        self._ws = await websockets.connect(self._ws_url, ping_interval=30)
        log.info("WebSocket connected", url=self._ws_url)

    async def subscribe(self, ticker: str, tr_id: str = endpoints.TR_WS_EXECUTION) -> None:
        """Subscribe to real-time data for a ticker."""
        if self._ws is None:
            raise RuntimeError("WebSocket not connected")

        msg = json.dumps({
            "header": {
                "approval_key": self._approval_key,
                "custtype": "P",
                "tr_type": "1",
                "content-type": "utf-8",
            },
            "body": {
                "input": {
                    "tr_id": tr_id,
                    "tr_key": ticker,
                },
            },
        })
        await self._ws.send(msg)
        self._subscriptions.add(ticker)
        log.info("Subscribed", ticker=ticker, tr_id=tr_id)

    async def unsubscribe(self, ticker: str, tr_id: str = endpoints.TR_WS_EXECUTION) -> None:
        """Unsubscribe from a ticker."""
        if self._ws is None:
            return

        msg = json.dumps({
            "header": {
                "approval_key": self._approval_key,
                "custtype": "P",
                "tr_type": "2",
                "content-type": "utf-8",
            },
            "body": {
                "input": {
                    "tr_id": tr_id,
                    "tr_key": ticker,
                },
            },
        })
        await self._ws.send(msg)
        self._subscriptions.discard(ticker)

    async def listen(self) -> AsyncIterator[RealtimeQuote]:
        """Yield parsed real-time quotes from the WebSocket stream."""
        if self._ws is None:
            raise RuntimeError("WebSocket not connected")

        try:
            async for raw in self._ws:
                try:
                    quote = self._parse_message(raw)
                    if quote:
                        yield quote
                except Exception as e:
                    log.debug("Parse error", error=str(e))
        except websockets.ConnectionClosed:
            log.warning("WebSocket connection closed")
        except Exception as e:
            log.error("WebSocket error", error=str(e))

    def _parse_message(self, raw: str | bytes) -> RealtimeQuote | None:
        """Parse KIS WebSocket message (pipe-delimited format)."""
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")

        # Control messages come as JSON
        if raw.startswith("{"):
            data = json.loads(raw)
            header = data.get("header", {})
            if header.get("tr_id") == "PINGPONG":
                return None
            log.debug("Control message", data=data)
            return None

        # Data messages are pipe-delimited: header|count|data
        parts = raw.split("|")
        if len(parts) < 4:
            return None

        # parts[0] = encrypt flag, parts[1] = tr_id, parts[2] = count
        tr_id = parts[1]
        data_str = parts[3]

        if tr_id == endpoints.TR_WS_EXECUTION:
            fields = data_str.split("^")
            if len(fields) < 15:
                return None
            return RealtimeQuote(
                ticker=fields[0],
                time=fields[1],
                price=int(fields[2]),
                change=int(fields[4]) if fields[3] != "5" else -int(fields[4]),
                volume=int(fields[12]),
            )

        return None

    async def close(self) -> None:
        """Close the WebSocket connection."""
        if self._ws:
            await self._ws.close()
            self._ws = None
            log.info("WebSocket closed")

    async def reconnect(self, max_retries: int = 5) -> None:
        """Reconnect with exponential backoff."""
        for attempt in range(1, max_retries + 1):
            try:
                await self.connect()
                # Re-subscribe
                for ticker in list(self._subscriptions):
                    await self.subscribe(ticker)
                return
            except Exception as e:
                delay = 2 ** attempt
                log.warning("Reconnect failed", attempt=attempt, delay=delay, error=str(e))
                await asyncio.sleep(delay)
        raise RuntimeError("WebSocket reconnection failed after max retries")
