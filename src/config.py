from functools import lru_cache
from pathlib import Path

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Pipeline settings. Override any value with an EXO_* environment variable or a .env file."""

    model_config = SettingsConfigDict(
        env_prefix="EXO_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    nasa_tap_url: AnyHttpUrl = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
    nasa_table: str = "pscomppars"
    request_timeout: int = Field(default=60, gt=0, le=600)

    radius_threshold: float = Field(default=2.0, gt=0, le=30)
    training_method: str = "Transit"
    estimated_mass_keyword: str = Field(default="relationship", min_length=1)

    table_name: str = Field(default="exoplanets", pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    output_dir: Path = Path("outputs")

    @field_validator("output_dir")
    @classmethod
    def make_absolute(cls, value: Path) -> Path:
        return value if value.is_absolute() else PROJECT_ROOT / value

    @property
    def database_path(self) -> Path:
        return self.output_dir / "exoplanets.db"

    @property
    def csv_path(self) -> Path:
        return self.output_dir / "exoplanets.csv"

    @property
    def rejected_csv_path(self) -> Path:
        return self.output_dir / "rejected_records.csv"

    @property
    def summary_path(self) -> Path:
        return self.output_dir / "pipeline_summary.json"

    @property
    def findings_path(self) -> Path:
        return self.output_dir / "eda_findings.txt"

    @property
    def plots_dir(self) -> Path:
        return self.output_dir / "plots"

    @property
    def raw_snapshot_path(self) -> Path:
        return self.output_dir / "raw_pscomppars.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
