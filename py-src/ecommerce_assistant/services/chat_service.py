import asyncio
import logging

from haystack import Document
from haystack.core.errors import PipelineRuntimeError
from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config
from ecommerce_assistant.exceptions import ChatServiceError
from ecommerce_assistant.rag.pipeline import build_rag_pipeline

logger = logging.getLogger(__name__)


class ChatService:
    def __init__(self, cfg: Config, store: PgvectorDocumentStore) -> None:
        self._pipeline = build_rag_pipeline(cfg, store)

    async def chat(self, site_id: int, query: str) -> tuple[str, list[Document]]:
        filters = {"field": "meta.site_id", "operator": "==", "value": site_id}

        try:
            result = await asyncio.to_thread(
                self._pipeline.run,
                {
                    "embedder": {"text": query},
                    "retriever": {"filters": filters},
                    "prompt_builder": {"query": query},
                },
                include_outputs_from={"retriever"},
            )
        except PipelineRuntimeError as e:
            raise ChatServiceError(str(e)) from e

        answer: str = result["generator"]["replies"][0]
        documents: list[Document] = result["retriever"]["documents"]
        return answer, documents
