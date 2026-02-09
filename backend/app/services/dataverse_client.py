import asyncio
import requests
from typing import Optional

from app.core.config import get_settings
from app.services.auth import get_auth_service


class DataverseClient:
    def __init__(self):
        self.settings = get_settings()
        self.auth = get_auth_service()
        self.base_url = self.settings.dataverse_api_base

    def _get_headers(self) -> dict[str, str]:
        headers = self.auth.get_auth_header()
        headers["Content-Type"] = "application/json"
        headers["Accept"] = "application/json"
        headers["OData-MaxVersion"] = "4.0"
        headers["OData-Version"] = "4.0"
        headers["Prefer"] = "odata.maxpagesize=5000"
        return headers

    def _query_table_sync(
        self,
        table_name: str,
        select: Optional[str] = None,
        filter: Optional[str] = None,
        expand: Optional[str] = None,
        orderby: Optional[str] = None,
        top: Optional[int] = None,
    ) -> list[dict]:
        """Synchronous query using requests (handles Dataverse pagination correctly)."""
        url = f"{self.base_url}/{table_name}"
        params = {}
        if select:
            params["$select"] = select
        if filter:
            params["$filter"] = filter
        if expand:
            params["$expand"] = expand
        if orderby:
            params["$orderby"] = orderby
        if top:
            params["$top"] = str(top)

        all_items = []

        # First request with params
        response = requests.get(url, headers=self._get_headers(), params=params, timeout=120)
        response.raise_for_status()
        data = response.json()
        all_items.extend(data.get("value", []))

        # Follow pagination links
        next_link = data.get("@odata.nextLink")
        while next_link:
            response = requests.get(next_link, headers=self._get_headers(), timeout=120)
            response.raise_for_status()
            data = response.json()
            all_items.extend(data.get("value", []))
            next_link = data.get("@odata.nextLink")

        return all_items

    async def query_table(
        self,
        table_name: str,
        select: Optional[str] = None,
        filter: Optional[str] = None,
        expand: Optional[str] = None,
        orderby: Optional[str] = None,
        top: Optional[int] = None,
    ) -> list[dict]:
        """Async wrapper around synchronous Dataverse query."""
        return await asyncio.to_thread(
            self._query_table_sync, table_name, select, filter, expand, orderby, top
        )

    async def get_single(
        self,
        table_name: str,
        record_id: str,
        select: Optional[str] = None,
    ) -> dict:
        """Get a single record by ID."""
        url = f"{self.base_url}/{table_name}({record_id})"
        params = {}
        if select:
            params["$select"] = select

        def _fetch():
            response = requests.get(url, headers=self._get_headers(), params=params, timeout=30)
            response.raise_for_status()
            return response.json()

        return await asyncio.to_thread(_fetch)
