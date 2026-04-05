"""Tests for KIS REST client."""

from __future__ import annotations

import pytest
import respx
import httpx

from fogpredict.kis.auth import KISAuth
from fogpredict.kis.client import KISClient
from fogpredict.kis import endpoints


@pytest.fixture
def mock_auth():
    """Create a KISAuth with mocked token endpoint."""
    return KISAuth("test_key", "test_secret", is_paper=True)


@pytest.mark.asyncio
async def test_get_price():
    base_url = endpoints.PAPER_BASE_URL

    with respx.mock:
        # Mock token
        respx.post(f"{base_url}{endpoints.TOKEN_PATH}").mock(
            return_value=httpx.Response(200, json={
                "access_token": "tok", "token_type": "Bearer", "expires_in": 86400,
            })
        )
        # Mock price
        respx.get(f"{base_url}{endpoints.PRICE_PATH}").mock(
            return_value=httpx.Response(200, json={
                "rt_cd": "0",
                "msg1": "OK",
                "output": {
                    "hts_kor_isnm": "삼성전자",
                    "stck_prpr": "72000",
                    "prdy_vrss": "500",
                    "prdy_ctrt": "0.70",
                    "acml_vol": "15000000",
                    "stck_hgpr": "72500",
                    "stck_lwpr": "71000",
                    "stck_oprc": "71500",
                },
            })
        )

        auth = KISAuth("test_key", "test_secret", is_paper=True)
        client = KISClient(auth, is_paper=True)

        quote = await client.get_price("005930")

        assert quote.ticker == "005930"
        assert quote.name == "삼성전자"
        assert quote.price == 72000
        assert quote.volume == 15000000

        await client.close()


@pytest.mark.asyncio
async def test_get_daily_ohlcv():
    base_url = endpoints.PAPER_BASE_URL

    with respx.mock:
        respx.post(f"{base_url}{endpoints.TOKEN_PATH}").mock(
            return_value=httpx.Response(200, json={
                "access_token": "tok", "token_type": "Bearer", "expires_in": 86400,
            })
        )
        respx.get(f"{base_url}{endpoints.DAILY_PRICE_PATH}").mock(
            return_value=httpx.Response(200, json={
                "rt_cd": "0",
                "output2": [
                    {
                        "stck_bsop_date": "20250401",
                        "stck_oprc": "71000",
                        "stck_hgpr": "73000",
                        "stck_lwpr": "70500",
                        "stck_clpr": "72000",
                        "acml_vol": "12000000",
                    },
                    {
                        "stck_bsop_date": "20250402",
                        "stck_oprc": "72000",
                        "stck_hgpr": "74000",
                        "stck_lwpr": "71500",
                        "stck_clpr": "73500",
                        "acml_vol": "14000000",
                    },
                ],
            })
        )

        auth = KISAuth("test_key", "test_secret", is_paper=True)
        client = KISClient(auth, is_paper=True)

        records = await client.get_daily_ohlcv("005930", "20250401", "20250402")

        assert len(records) == 2
        assert records[0].ticker == "005930"
        assert records[0].close == 72000
        assert records[1].close == 73500

        await client.close()
