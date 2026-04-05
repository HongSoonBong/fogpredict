"""Streamlit dashboard for portfolio monitoring."""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

from fogpredict.config import settings


def get_db_path() -> str:
    return str(settings.db_full_path)


def query_df(query: str, db_path: str | None = None) -> pd.DataFrame:
    """Execute a query and return results as DataFrame."""
    path = db_path or get_db_path()
    if not Path(path).exists():
        return pd.DataFrame()
    conn = sqlite3.connect(path)
    try:
        return pd.read_sql_query(query, conn)
    except Exception:
        return pd.DataFrame()
    finally:
        conn.close()


def main() -> None:
    st.set_page_config(page_title="FogPredict", page_icon="📈", layout="wide")
    st.title("📈 FogPredict - 주식 자동매매 대시보드")

    # Sidebar
    st.sidebar.header("설정")
    auto_refresh = st.sidebar.checkbox("자동 새로고침 (30초)", value=False)
    if auto_refresh:
        st.rerun()

    # ── Portfolio Overview ────────────────────────────────────
    st.header("포트폴리오 현황")

    snapshots = query_df(
        "SELECT total_eval, total_pnl, cash, created_at "
        "FROM portfolio_snapshots ORDER BY created_at DESC LIMIT 1"
    )

    if not snapshots.empty:
        row = snapshots.iloc[0]
        col1, col2, col3 = st.columns(3)
        col1.metric("총 평가금액", f"{int(row['total_eval']):,}원")
        col2.metric("총 손익", f"{row['total_pnl']:+,.0f}원")
        col3.metric("예수금", f"{int(row['cash']):,}원")
    else:
        st.info("포트폴리오 데이터가 없습니다. 매매를 시작하면 여기에 표시됩니다.")

    # ── P&L Chart ─────────────────────────────────────────────
    st.header("손익 추이")

    pnl_history = query_df(
        "SELECT total_eval, total_pnl, cash, created_at "
        "FROM portfolio_snapshots ORDER BY created_at ASC LIMIT 90"
    )

    if not pnl_history.empty:
        pnl_history["created_at"] = pd.to_datetime(pnl_history["created_at"])
        st.line_chart(pnl_history.set_index("created_at")[["total_eval"]])
    else:
        st.info("아직 수집된 데이터가 없습니다.")

    # ── Recent Trades ─────────────────────────────────────────
    st.header("최근 거래내역")

    trades = query_df(
        "SELECT ticker, side, qty, price, order_no, strategy, reason, created_at "
        "FROM trades ORDER BY created_at DESC LIMIT 20"
    )

    if not trades.empty:
        st.dataframe(trades, use_container_width=True)
    else:
        st.info("거래 내역이 없습니다.")

    # ── Market Data ───────────────────────────────────────────
    st.header("시세 데이터")

    tickers = query_df("SELECT DISTINCT ticker FROM ohlcv ORDER BY ticker")
    if not tickers.empty:
        selected = st.selectbox("종목 선택", tickers["ticker"].tolist())
        ohlcv = query_df(
            f"SELECT date, open, high, low, close, volume FROM ohlcv "
            f"WHERE ticker = '{selected}' ORDER BY date DESC LIMIT 60"
        )
        if not ohlcv.empty:
            ohlcv = ohlcv.sort_values("date")
            st.line_chart(ohlcv.set_index("date")[["close"]])
            with st.expander("상세 데이터"):
                st.dataframe(ohlcv, use_container_width=True)
    else:
        st.info("시세 데이터가 없습니다.")


if __name__ == "__main__":
    main()
