from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    api_base_url: str = "https://brasilapi.com.br/api/isbn/v1/{}"
    api_timeout_seconds: int = 15
    api_max_retries: int = 5
    api_retry_interval_seconds: float = 1.0

    @property
    def root_dir(self) -> Path:
        if getattr(sys, "frozen", False):
            return Path(sys.executable).resolve().parent

        return Path(__file__).resolve().parent.parent

    @property
    def data_dir(self) -> Path:
        path = self.root_dir / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def database_path(self) -> Path:
        return self.data_dir / "biblioteca.db"

    @property
    def covers_dir(self) -> Path:
        path = self.root_dir / "capas"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def exports_dir(self) -> Path:
        path = self.root_dir / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path


CONFIG = AppConfig()
