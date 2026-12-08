"""Health-check routes.

GET  /ai/health         → liveness: the process answers
GET  /ai/health/ready   → readiness: LLM client, RAG index and database are
                          usable (503 otherwise) — used by the container
                          healthcheck
GET  /actuator/health   → liveness, for Spring/Eureka compatibility
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy import text

from app.models import database
from app.models.schemas import HealthResponse
from app.services.llm_service import llm_service
from app.services.rag_service import rag_service

router = APIRouter(tags=["health"])


@router.get("/ai/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Return service health status."""
    return HealthResponse()


async def _database_ok() -> bool:
    try:
        async with database.engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # any failure means "not ready"
        logger.warning(f"Readiness: database unreachable ({type(exc).__name__})")
        return False


@router.get("/ai/health/ready")
async def ready() -> JSONResponse:
    """Report DOWN (503) when a dependency the answers rely on is missing.

    Without the RAG index the model would answer with no sources and none of
    the safety rules; without the LLM or the database nothing works at all.
    """
    components = {
        "llm": llm_service.is_available,
        "rag": rag_service.is_ready,
        "database": await _database_ok(),
    }
    up = all(components.values())
    return JSONResponse(
        status_code=200 if up else 503,
        content={
            "status": "UP" if up else "DOWN",
            "components": {name: "UP" if ok else "DOWN" for name, ok in components.items()},
        },
    )


@router.get("/actuator/health", response_model=HealthResponse)
async def actuator_health() -> HealthResponse:
    """Eureka-compatible health endpoint (mirrors /ai/health)."""
    return HealthResponse()
