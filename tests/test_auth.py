"""Tests for KIS authentication."""

from __future__ import annotations

import pytest
import respx
import httpx

from fogpredict.kis.auth import KISAuth
from fogpredict.kis import endpoints


@pytest.mark.asyncio
async def test_get_token_issues_new():
    """Test that get_token fetches a new token when none exists."""
    base_url = endpoints.PAPER_BASE_URL

    with respx.mock:
        respx.post(f"{base_url}{endpoints.TOKEN_PATH}").mock(
            return_value=httpx.Response(200, json={
                "access_token": "test_token_123",
                "token_type": "Bearer",
                "expires_in": 86400,
            })
        )

        auth = KISAuth("test_key", "test_secret", is_paper=True)
        token = await auth.get_token()

        assert token == "test_token_123"


@pytest.mark.asyncio
async def test_get_token_caches():
    """Test that subsequent calls return cached token."""
    base_url = endpoints.PAPER_BASE_URL

    with respx.mock:
        route = respx.post(f"{base_url}{endpoints.TOKEN_PATH}").mock(
            return_value=httpx.Response(200, json={
                "access_token": "cached_token",
                "token_type": "Bearer",
                "expires_in": 86400,
            })
        )

        auth = KISAuth("test_key", "test_secret", is_paper=True)
        token1 = await auth.get_token()
        token2 = await auth.get_token()

        assert token1 == token2 == "cached_token"
        assert route.call_count == 1  # Only one API call


@pytest.mark.asyncio
async def test_get_approval_key():
    """Test WebSocket approval key retrieval."""
    base_url = endpoints.PAPER_BASE_URL

    with respx.mock:
        respx.post(f"{base_url}{endpoints.APPROVAL_PATH}").mock(
            return_value=httpx.Response(200, json={
                "approval_key": "ws_approval_key_456",
            })
        )

        auth = KISAuth("test_key", "test_secret", is_paper=True)
        key = await auth.get_approval_key()

        assert key == "ws_approval_key_456"


def test_common_headers():
    """Test header construction."""
    auth = KISAuth("my_key", "my_secret", is_paper=True)
    headers = auth.get_common_headers("bearer_token")

    assert headers["authorization"] == "Bearer bearer_token"
    assert headers["appkey"] == "my_key"
    assert headers["appsecret"] == "my_secret"
    assert headers["custtype"] == "P"
