from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    data_dir: Path = Path.home() / "cascade_data"
    port: int = 8765

    class Config:
        env_file = ".env"

settings = Settings()

# Ensure directories exist on import
for sub in ["cohort", "bfc", "claims/tbgjme20", "claims/tbgjme30",
            "claims/tbgjme40", "claims/tbgjme60", "checkup",
            "death", "ltc", "output"]:
    (settings.data_dir / sub).mkdir(parents=True, exist_ok=True)
