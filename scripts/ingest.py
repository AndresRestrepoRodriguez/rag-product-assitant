import logging
import sys

from ecommerce_assistant.config import Config, setup_logging
from ecommerce_assistant.ingestion.pipeline import build_ingestion_pipeline
from ecommerce_assistant.store import build_document_store

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    cfg = Config()  # pyright: ignore[reportCallIssue]
    setup_logging(cfg)
    logger.info("Configuration loaded: %s", cfg)

    catalog_path = (
        sys.argv[1] if len(sys.argv) > 1 else "data/product_catalog_dataset.json"
    )
    logger.info("Starting ingestion from %s", catalog_path)

    store = build_document_store(cfg)
    pipeline = build_ingestion_pipeline(cfg, store)
    result = pipeline.run({"converter": {"file_path": catalog_path}})
    count = result["writer"]["documents_written"]
    logger.info("Ingested %d documents", count)
