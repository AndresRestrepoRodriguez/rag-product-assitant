import logging
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    dev_mode: bool = True
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    cors_origins: str = "http://localhost:5173"

    gemini_api_key: SecretStr
    pgvector_connection_string: str = (
        "postgresql://zooplus:zooplus@localhost:5433/zooplus"
    )
    embedding_model: str = "gemini-embedding-2"
    embedding_dimension: int = 3072
    generation_model: str = "gemini/gemini-2.5-flash"
    rag_top_k: int = 5
    generation_max_tokens: int = 512


def setup_logging(cfg: Config) -> None:
    logging.basicConfig(
        level=cfg.log_level.upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
