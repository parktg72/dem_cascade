from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

# Resolve .env relative to this file so it works regardless of CWD
# (Electron may set CWD to the app root or elsewhere on Windows)
_ENV_FILE = Path(__file__).parent.parent / ".env"

_DATA_SUBDIRS = (
    "cohort", "bfc",
    "claims/tbgjme20", "claims/tbgjme30", "claims/tbgjme40", "claims/tbgjme60",
    "checkup", "death", "ltc", "output",
)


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
    hana_ssl_validate: bool = True

    # Pseudonymization salt — MUST be set in .env (CASCADE_SALT=...).
    # Empty default forces explicit configuration; startup validation below.
    cascade_salt: str = ""


settings = Settings()


_INSECURE_SALTS = {"", "cascade_salt_2024", "changeme", "test", "default"}


def validate_runtime_config() -> None:
    """Fail-fast on insecure defaults. Call at app startup."""
    if settings.cascade_salt in _INSECURE_SALTS or len(settings.cascade_salt) < 16:
        raise RuntimeError(
            "CASCADE_SALT must be set in .env to a secret value >= 16 chars. "
            "This salt pseudonymizes PHI identifiers; a predictable salt "
            "enables re-identification across cohorts."
        )


def ensure_data_dirs() -> None:
    """Create expected subdirectories under data_dir. Call at app startup."""
    for sub in _DATA_SUBDIRS:
        (settings.data_dir / sub).mkdir(parents=True, exist_ok=True)
