from haystack.utils import Secret
from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config


def build_document_store(cfg: Config) -> PgvectorDocumentStore:
    return PgvectorDocumentStore(
        connection_string=Secret.from_token(cfg.pgvector_connection_string),
        embedding_dimension=cfg.embedding_dimension,
        recreate_table=False,
    )
