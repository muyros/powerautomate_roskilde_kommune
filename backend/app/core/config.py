from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from dotenv import dotenv_values


_env_path = Path(__file__).resolve().parent.parent.parent / ".env"
_dotenv = dotenv_values(_env_path) if _env_path.exists() else {}


@dataclass
class Settings:
    azure_tenant_id: str = _dotenv.get("AZURE_TENANT_ID", "4336e778-297e-4975-a735-269f7a68f892")
    azure_client_id: str = _dotenv.get("AZURE_CLIENT_ID", "b1067d3d-5b8f-4940-9128-09a9cda3c417")
    azure_client_secret: str = _dotenv.get("AZURE_CLIENT_SECRET", "")

    dataverse_url: str = _dotenv.get("DATAVERSE_URL", "org9f460013.crm4.dynamics.com")

    script_workqueue_id: str = "3c72e96e-7b4a-f011-877a-7ced8d155826"

    cors_origins: str = _dotenv.get("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def dataverse_api_base(self) -> str:
        return f"https://{self.dataverse_url}/api/data/v9.2"

    @property
    def dataverse_scope(self) -> str:
        return f"https://{self.dataverse_url}/.default"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
