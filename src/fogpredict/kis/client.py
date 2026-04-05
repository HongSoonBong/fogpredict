"""KIS Open API REST client for market data and trading."""

from __future__ import annotations

import asyncio

import httpx

from fogpredict.kis import endpoints
from fogpredict.kis.auth import KISAuth
from fogpredict.kis.models import (
    AccountSummary,
    BalanceItem,
    OHLCV,
    OrderRequest,
    OrderResponse,
    OrderSide,
    StockQuote,
)
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)

# Max retries on rate-limit or transient errors
_MAX_RETRIES = 3
_RETRY_DELAY = 1.0


class KISClient:
    """REST client wrapping KIS Open API endpoints."""

    def __init__(self, auth: KISAuth, *, is_paper: bool = True) -> None:
        self._auth = auth
        self.is_paper = is_paper
        self._base_url = endpoints.get_base_url(is_paper)
        self._http = httpx.AsyncClient(base_url=self._base_url, timeout=15.0)

    async def close(self) -> None:
        await self._http.aclose()

    async def _headers(self, tr_id: str) -> dict[str, str]:
        token = await self._auth.get_token()
        headers = self._auth.get_common_headers(token)
        headers["tr_id"] = tr_id
        return headers

    async def _get(self, path: str, tr_id: str, params: dict) -> dict:
        headers = await self._headers(tr_id)
        for attempt in range(1, _MAX_RETRIES + 1):
            resp = await self._http.get(path, headers=headers, params=params)
            if resp.status_code == 429:
                delay = _RETRY_DELAY * attempt
                log.warning("Rate limited, retrying", attempt=attempt, delay=delay)
                await asyncio.sleep(delay)
                continue
            resp.raise_for_status()
            data = resp.json()
            if data.get("rt_cd") != "0":
                raise RuntimeError(f"KIS API error: {data.get('msg1', 'unknown')}")
            return data
        raise RuntimeError("Max retries exceeded for KIS API request")

    async def _post(self, path: str, tr_id: str, body: dict) -> dict:
        headers = await self._headers(tr_id)
        for attempt in range(1, _MAX_RETRIES + 1):
            resp = await self._http.post(path, headers=headers, json=body)
            if resp.status_code == 429:
                delay = _RETRY_DELAY * attempt
                log.warning("Rate limited, retrying", attempt=attempt, delay=delay)
                await asyncio.sleep(delay)
                continue
            resp.raise_for_status()
            data = resp.json()
            if data.get("rt_cd") != "0":
                raise RuntimeError(f"KIS API error: {data.get('msg1', 'unknown')}")
            return data
        raise RuntimeError("Max retries exceeded for KIS API request")

    # ── Market Data ──────────────────────────────────────────────

    async def get_price(self, ticker: str) -> StockQuote:
        """Get current stock price (현재가 조회)."""
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": ticker,
        }
        data = await self._get(endpoints.PRICE_PATH, endpoints.TR_PRICE, params)
        out = data["output"]
        return StockQuote(
            ticker=ticker,
            name=out.get("hts_kor_isnm", ""),
            price=int(out.get("stck_prpr", 0)),
            change=int(out.get("prdy_vrss", 0)),
            change_rate=float(out.get("prdy_ctrt", 0)),
            volume=int(out.get("acml_vol", 0)),
            high=int(out.get("stck_hgpr", 0)),
            low=int(out.get("stck_lwpr", 0)),
            open=int(out.get("stck_oprc", 0)),
        )

    async def get_daily_ohlcv(
        self, ticker: str, start: str, end: str, period: str = "D"
    ) -> list[OHLCV]:
        """Get daily OHLCV data (일봉 조회)."""
        params = {
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": ticker,
            "FID_INPUT_DATE_1": start,
            "FID_INPUT_DATE_2": end,
            "FID_PERIOD_DIV_CODE": period,
            "FID_ORG_ADJ_PRC": "0",
        }
        data = await self._get(endpoints.DAILY_PRICE_PATH, endpoints.TR_DAILY_PRICE, params)
        results = []
        for item in data.get("output2", []):
            if not item.get("stck_bsop_date"):
                continue
            results.append(
                OHLCV(
                    ticker=ticker,
                    date=item["stck_bsop_date"],
                    open=int(item.get("stck_oprc", 0)),
                    high=int(item.get("stck_hgpr", 0)),
                    low=int(item.get("stck_lwpr", 0)),
                    close=int(item.get("stck_clpr", 0)),
                    volume=int(item.get("acml_vol", 0)),
                )
            )
        return results

    # ── Trading ──────────────────────────────────────────────────

    async def place_order(self, req: OrderRequest) -> OrderResponse:
        """Place a buy or sell order (매수/매도 주문)."""
        if req.side == OrderSide.BUY:
            tr_id = endpoints.get_buy_tr_id(self.is_paper)
        else:
            tr_id = endpoints.get_sell_tr_id(self.is_paper)

        acct = self._auth.app_key  # will be replaced with actual account
        body = {
            "PDNO": req.ticker,
            "ORD_DVSN": req.order_type.value,
            "ORD_QTY": str(req.qty),
            "ORD_UNPR": str(req.price),
        }
        log.info(
            "Placing order",
            side=req.side.value,
            ticker=req.ticker,
            qty=req.qty,
            price=req.price,
        )
        try:
            data = await self._post(endpoints.ORDER_CASH_PATH, tr_id, body)
            out = data.get("output", {})
            return OrderResponse(
                success=True,
                order_no=out.get("ODNO", ""),
                message=data.get("msg1", ""),
            )
        except Exception as e:
            log.error("Order failed", error=str(e))
            return OrderResponse(success=False, message=str(e))

    async def cancel_order(
        self, order_no: str, ticker: str, qty: int, is_all: bool = True
    ) -> OrderResponse:
        """Cancel an existing order (주문 취소)."""
        tr_id = endpoints.get_cancel_tr_id(self.is_paper)
        body = {
            "KRX_FWDG_ORD_ORGNO": "",
            "ORGN_ODNO": order_no,
            "ORD_DVSN": "00",
            "RVSE_CNCL_DVSN_CD": "02",  # 02=취소
            "ORD_QTY": str(qty),
            "ORD_UNPR": "0",
            "QTY_ALL_ORD_YN": "Y" if is_all else "N",
        }
        try:
            data = await self._post(endpoints.ORDER_CANCEL_PATH, tr_id, body)
            return OrderResponse(
                success=True,
                order_no=data.get("output", {}).get("ODNO", ""),
                message=data.get("msg1", ""),
            )
        except Exception as e:
            log.error("Cancel failed", error=str(e))
            return OrderResponse(success=False, message=str(e))

    # ── Account ──────────────────────────────────────────────────

    async def get_balance(self, account_no: str) -> AccountSummary:
        """Get account balance and holdings (잔고 조회)."""
        cano, acnt_prdt_cd = account_no.split("-")
        tr_id = endpoints.get_balance_tr_id(self.is_paper)
        params = {
            "CANO": cano,
            "ACNT_PRDT_CD": acnt_prdt_cd,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "02",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "01",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        }
        data = await self._get(endpoints.BALANCE_PATH, tr_id, params)

        holdings = []
        for item in data.get("output1", []):
            if int(item.get("hldg_qty", 0)) == 0:
                continue
            holdings.append(
                BalanceItem(
                    ticker=item.get("pdno", ""),
                    name=item.get("prdt_name", ""),
                    qty=int(item.get("hldg_qty", 0)),
                    avg_price=float(item.get("pchs_avg_pric", 0)),
                    current_price=int(item.get("prpr", 0)),
                    pnl=float(item.get("evlu_pfls_amt", 0)),
                    pnl_rate=float(item.get("evlu_pfls_rt", 0)),
                )
            )

        summary = data.get("output2", [{}])[0] if data.get("output2") else {}
        return AccountSummary(
            total_eval=int(summary.get("tot_evlu_amt", 0)),
            total_pnl=float(summary.get("evlu_pfls_smtl_amt", 0)),
            cash=int(summary.get("dnca_tot_amt", 0)),
            holdings=holdings,
        )
