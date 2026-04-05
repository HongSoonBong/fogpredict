"""KIS Open API OAuth token lifecycle management."""

from __future__ import annotations

import httpx

from fogpredict.kis import endpoints
from fogpredict.kis.models import OAuthToken
from fogpredict.utils.logger import get_logger

log = get_logger(__name__)


class KISAuth:
    """Manages OAuth token issuance and caching for KIS Open API."""

    def __init__(self, app_key: str, app_secret: str, *, is_paper: bool = True) -> None:
        self.app_key = app_key
        self.app_secret = app_secret
        self.is_paper = is_paper
        self._base_url = endpoints.get_base_url(is_paper)
        self._token: OAuthToken | None = None
        self._approval_key: str | None = None

        if not is_paper:
            log.warning("KISAuth initialized in REAL TRADING mode")

    async def get_token(self) -> str:
        """Return a valid access token, refreshing if expired."""
        if self._token is None or self._token.is_expired:
            self._token = await self._issue_token()
            log.info("Token issued", expires_in=self._token.expires_in)
        return self._token.access_token

    async def get_approval_key(self) -> str:
        """Get WebSocket approval key."""
        if self._approval_key is None:
            self._approval_key = await self._issue_approval_key()
        return self._approval_key

    async def _issue_token(self) -> OAuthToken:
        """Request a new OAuth token from KIS API."""
        url = f"{self._base_url}{endpoints.TOKEN_PATH}"
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=body, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()
        return OAuthToken(
            access_token=data["access_token"],
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in", 86400),
        )

    async def _issue_approval_key(self) -> str:
        """Request a WebSocket approval key."""
        url = f"{self._base_url}{endpoints.APPROVAL_PATH}"
        body = {
            "grant_type": "client_credentials",
            "appkey": self.app_key,
            "secretkey": self.app_secret,
        }
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=body, timeout=10.0)
            resp.raise_for_status()
            data = resp.json()
        return data["approval_key"]

    def get_common_headers(self, token: str) -> dict[str, str]:
        """Return headers required for all KIS REST API calls."""
        return {
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": self.app_key,
            "appsecret": self.app_secret,
            "custtype": "P",
        }
