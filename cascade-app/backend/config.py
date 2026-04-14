from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

# Resolve .env relative to this file so it works regardless of CWD
# (Electron may set CWD to the app root or elsewhere on Windows)
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Override with DATA_DIR env var (e.g. in .env: DATA_DIR=C:/cascade_data)
    data_dir: Path = Path.home() / "cascade_data"
    port: int = 8765

    # HANA connection defaults — override in .env
    hana_host: str = ""
    hana_port: int = 30015
    hana_user: str = ""
    hana_password: str = ""


settings = Settings()

# Ensure output directories exist on startup
for sub in [
    "cohort", "bfc",
    "claims/tbgjme20", "claims/tbgjme30", "claims/tbgjme40", "claims/tbgjme60",
    "checkup", "death", "ltc", "output",
]:
    (settings.data_dir / sub).mkdir(parents=True, exist_ok=True)
