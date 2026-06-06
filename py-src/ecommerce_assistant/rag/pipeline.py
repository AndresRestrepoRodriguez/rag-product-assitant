from haystack import Pipeline
from haystack.components.builders import PromptBuilder
from haystack.utils.auth import Secret
from haystack_integrations.components.connectors.langfuse import LangfuseConnector
from haystack_integrations.components.embedders.google_genai import (
    GoogleGenAITextEmbedder,
)
from haystack_integrations.components.retrievers.pgvector import (
    PgvectorEmbeddingRetriever,
)
from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config
from ecommerce_assistant.rag.components import LiteLLMGenerator
from ecommerce_assistant.rag.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


def build_rag_pipeline(cfg: Config, store: PgvectorDocumentStore) -> Pipeline:
    api_key = cfg.gemini_api_key.get_secret_value()

    pipeline = Pipeline()
    pipeline.add_component("tracer", LangfuseConnector("ecommerce-assistant"))
    pipeline.add_component(
        "embedder",
        GoogleGenAITextEmbedder(
            api_key=Secret.from_token(api_key),
            model=cfg.embedding_model,
            config={"output_dimensionality": cfg.embedding_dimension},
        ),
    )
    pipeline.add_component(
        "retriever",
        PgvectorEmbeddingRetriever(document_store=store, top_k=cfg.rag_top_k),
    )
    pipeline.add_component(
        "prompt_builder", PromptBuilder(template=USER_PROMPT_TEMPLATE)
    )
    pipeline.add_component(
        "generator",
        LiteLLMGenerator(
            model=cfg.generation_model,
            api_key=api_key,
            system_prompt=SYSTEM_PROMPT,
            max_tokens=cfg.generation_max_tokens,
        ),
    )

    pipeline.connect("embedder.embedding", "retriever.query_embedding")
    pipeline.connect("retriever.documents", "prompt_builder.documents")
    pipeline.connect("prompt_builder.prompt", "generator.prompt")

    return pipeline
