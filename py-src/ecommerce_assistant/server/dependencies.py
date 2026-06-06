from dataclasses import dataclass

from fastapi import Request
from haystack_integrations.document_stores.pgvector import PgvectorDocumentStore

from ecommerce_assistant.config import Config
from ecommerce_assistant.services.chat_service import ChatService


@dataclass
class Dependencies:
    config: Config
    store: PgvectorDocumentStore
    chat_service: ChatService


def get_config(request: Request) -> Config:
    state: Dependencies = request.app.state.dependencies
    return state.config


def get_chat_service(request: Request) -> ChatService:
    state: Dependencies = request.app.state.dependencies
    return state.chat_service
