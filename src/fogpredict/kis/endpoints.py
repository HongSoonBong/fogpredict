"""KIS Open API URL constants and TR-ID mappings."""

# Base URLs
REAL_BASE_URL = "https://openapi.koreainvestment.com:9443"
PAPER_BASE_URL = "https://openapivts.koreainvestment.com:29443"

# WebSocket URLs
REAL_WS_URL = "ws://ops.koreainvestment.com:21000"
PAPER_WS_URL = "ws://ops.koreainvestment.com:31000"

# Auth endpoints
TOKEN_PATH = "/oauth2/tokenP"
APPROVAL_PATH = "/oauth2/Approval"

# Quotation endpoints
PRICE_PATH = "/uapi/domestic-stock/v1/quotations/inquire-price"
DAILY_PRICE_PATH = "/uapi/domestic-stock/v1/quotations/inquire-daily-price"
MINUTE_PRICE_PATH = "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice"

# Trading endpoints
ORDER_CASH_PATH = "/uapi/domestic-stock/v1/trading/order-cash"
ORDER_CANCEL_PATH = "/uapi/domestic-stock/v1/trading/order-rvsecncl"
BALANCE_PATH = "/uapi/domestic-stock/v1/trading/inquire-balance"

# TR-IDs for quotations (same for real/paper)
TR_PRICE = "FHKST01010100"
TR_DAILY_PRICE = "FHKST01010400"
TR_MINUTE_PRICE = "FHKST01010500"

# TR-IDs for trading (real / paper)
TR_BUY_REAL = "TTTC0802U"
TR_BUY_PAPER = "VTTC0802U"
TR_SELL_REAL = "TTTC0801U"
TR_SELL_PAPER = "VTTC0801U"
TR_CANCEL_REAL = "TTTC0803U"
TR_CANCEL_PAPER = "VTTC0803U"
TR_BALANCE_REAL = "TTTC8434R"
TR_BALANCE_PAPER = "VTTC8434R"

# WebSocket TR-IDs
TR_WS_EXECUTION = "H0STCNT0"  # 체결가
TR_WS_ORDERBOOK = "H0STASP0"  # 호가


def get_base_url(is_paper: bool) -> str:
    return PAPER_BASE_URL if is_paper else REAL_BASE_URL


def get_ws_url(is_paper: bool) -> str:
    return PAPER_WS_URL if is_paper else REAL_WS_URL


def get_buy_tr_id(is_paper: bool) -> str:
    return TR_BUY_PAPER if is_paper else TR_BUY_REAL


def get_sell_tr_id(is_paper: bool) -> str:
    return TR_SELL_PAPER if is_paper else TR_SELL_REAL


def get_cancel_tr_id(is_paper: bool) -> str:
    return TR_CANCEL_PAPER if is_paper else TR_CANCEL_REAL


def get_balance_tr_id(is_paper: bool) -> str:
    return TR_BALANCE_PAPER if is_paper else TR_BALANCE_REAL
