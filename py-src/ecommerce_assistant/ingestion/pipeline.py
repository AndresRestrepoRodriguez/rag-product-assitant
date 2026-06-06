import logging

from haystack import Pipeline
from haystack.components.writers import DocumentWriter
from haystack.document_stores.types import DuplicatePolicy
from haystack.utils.auth import Secret
from haystack_integrations.components.embedders.google_genai import (
    GoogleGenAIDocumentEmbedder,
)
from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config
from ecommerce_assistant.ingestion.converter import CatalogJSONConverter

logger = logging.getLogger(__name__)


def build_ingestion_pipeline(cfg: Config, store: PgvectorDocumentStore) -> Pipeline:
    api_key = cfg.gemini_api_key.get_secret_value()

    pipeline = Pipeline()
    pipeline.add_component("converter", CatalogJSONConverter())
    pipeline.add_component(
        "embedder",
        GoogleGenAIDocumentEmbedder(
            api_key=Secret.from_token(api_key),
            model=cfg.embedding_model,
            config={"output_dimensionality": cfg.embedding_dimension},
        ),
    )
    pipeline.add_component(
        "writer",
        DocumentWriter(document_store=store, policy=DuplicatePolicy.OVERWRITE),
    )

    pipeline.connect("converter.documents", "embedder.documents")
    pipeline.connect("embedder.documents", "writer.documents")

    return pipeline
