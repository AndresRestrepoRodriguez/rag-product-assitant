import psycopg2
from fastapi import APIRouter, Depends

from ecommerce_assistant.config import Config
from ecommerce_assistant.server.dependencies import get_config
from ecommerce_assistant.server.models import HealthResponse
from ecommerce_assistant.version import __version__

router = APIRouter(tags=["ops"])


@router.get("/liveness")
async def liveness() -> dict:
    return {"ok": True, "version": __version__}


@router.get("/health", response_model=HealthResponse)
async def health(cfg: Config = Depends(get_config)) -> HealthResponse:
    try:
        conn = psycopg2.connect(cfg.pgvector_connection_string, connect_timeout=3)
        conn.close()
        db_status = "ok"
    except Exception:
        db_status = "unreachable"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        version=__version__,
    )
