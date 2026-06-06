import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ecommerce_assistant.config import Config, setup_logging
from ecommerce_assistant.exceptions import ChatServiceError
from ecommerce_assistant.server import dependencies
from ecommerce_assistant.server.routers.chat import router as chat_router
from ecommerce_assistant.server.routers.health import router as health_router
from ecommerce_assistant.services.chat_service import ChatService
from ecommerce_assistant.store import build_document_store
from ecommerce_assistant.version import __version__

logger = logging.getLogger(__name__)


def build_app(cfg: Config | None = None) -> FastAPI:
    if cfg is None:
        cfg = Config()  # pyright: ignore[reportCallIssue]
        setup_logging(cfg)

    logger.warning("Server version: %s", __version__)
    logger.warning("Configuration: %s", cfg)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        store = build_document_store(cfg)
        chat_service = ChatService(cfg, store)

        app.state.dependencies = dependencies.Dependencies(
            config=cfg,
            store=store,
            chat_service=chat_service,
        )
        logger.warning("Application ready")
        yield
        logger.warning("Shutting down")

    app = FastAPI(
        title="Ecommerce Assistant",
        version=__version__,
        lifespan=lifespan,
        debug=cfg.dev_mode,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins.split(","),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ChatServiceError)
    async def chat_service_error_handler(request: Request, exc: ChatServiceError) -> JSONResponse:
        logger.error("Chat service error: %s", exc)
        return JSONResponse(status_code=503, content={"detail": "Service temporarily unavailable"})

    app.include_router(health_router)
    app.include_router(chat_router)

    return app
