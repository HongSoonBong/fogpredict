"""Pydantic models for KIS API requests and responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class OAuthToken(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int = 86400
    issued_at: datetime = Field(default_factory=datetime.now)

    @property
    def is_expired(self) -> bool:
        elapsed = (datetime.now() - self.issued_at).total_seconds()
        return elapsed >= (self.expires_in - 300)  # 5 min buffer


class StockQuote(BaseModel):
    ticker: str
    name: str = ""
    price: int = 0                # 현재가
    change: int = 0               # 전일 대비
    change_rate: float = 0.0      # 등락률
    volume: int = 0               # 거래량
    high: int = 0                 # 고가
    low: int = 0                  # 저가
    open: int = 0                 # 시가


class OHLCV(BaseModel):
    ticker: str
    date: str                     # YYYYMMDD
    open: int
    high: int
    low: int
    close: int
    volume: int


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "01"   # 시장가
    LIMIT = "00"    # 지정가


class OrderRequest(BaseModel):
    ticker: str
    side: OrderSide
    qty: int
    price: int = 0                # 0 for market orders
    order_type: OrderType = OrderType.MARKET


class OrderResponse(BaseModel):
    success: bool
    order_no: str = ""
    message: str = ""


class BalanceItem(BaseModel):
    ticker: str
    name: str = ""
    qty: int = 0
    avg_price: float = 0.0
    current_price: int = 0
    pnl: float = 0.0
    pnl_rate: float = 0.0


class AccountSummary(BaseModel):
    total_eval: int = 0           # 총 평가금액
    total_pnl: float = 0.0       # 총 손익
    cash: int = 0                 # 예수금
    holdings: list[BalanceItem] = Field(default_factory=list)


class RealtimeQuote(BaseModel):
    ticker: str
    price: int
    volume: int
    time: str                     # HHMMSS
    change: int = 0
