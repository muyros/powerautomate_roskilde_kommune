import msal
import time
from functools import lru_cache
from typing import Optional

from app.core.config import get_settings


class AzureAuthService:
    def __init__(self):
        self.settings = get_settings()
        self._token_cache: Optional[dict] = None
        self._token_expiry: float = 0
        self._app = msal.ConfidentialClientApplication(
            client_id=self.settings.azure_client_id,
            client_credential=self.settings.azure_client_secret,
            authority=f"https://login.microsoftonline.com/{self.settings.azure_tenant_id}",
        )

    @property
    def scope(self) -> str:
        return self.settings.dataverse_scope

    def get_access_token(self) -> str:
        if self._token_cache and time.time() < self._token_expiry - 60:
            return self._token_cache["access_token"]

        result = self._app.acquire_token_silent(scopes=[self.scope], account=None)
        if not result:
            result = self._app.acquire_token_for_client(scopes=[self.scope])

        if "access_token" in result:
            self._token_cache = result
            self._token_expiry = time.time() + result.get("expires_in", 3600)
            return result["access_token"]

        raise Exception(
            f"Failed to acquire token: {result.get('error_description', 'Unknown error')}"
        )

    def get_auth_header(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.get_access_token()}"}


@lru_cache()
def get_auth_service() -> AzureAuthService:
    return AzureAuthService()
