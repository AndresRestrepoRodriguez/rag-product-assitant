import logging

from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config
from ecommerce_assistant.ingestion.pipeline import build_ingestion_pipeline

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self, cfg: Config, store: PgvectorDocumentStore) -> None:
        self._pipeline = build_ingestion_pipeline(cfg, store)

    def ingest(self, catalog_path: str) -> int:
        logger.info("Running ingestion pipeline for %s", catalog_path)
        result = self._pipeline.run({"converter": {"file_path": catalog_path}})
        count: int = result["writer"]["documents_written"]
        logger.info("Wrote %d documents to the store", count)
        return count
