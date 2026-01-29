from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.models.schemas import HealthCheck
from app.db.session import get_db
from app.db.redis_client import get_redis, RedisClient
from app.services.ollama_service import get_ollama, OllamaService
from app.core.config import get_settings

settings = get_settings()
router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthCheck)
async def health_check(
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    ollama: OllamaService = Depends(get_ollama)
):
    """
    Check health of all system components.
    Returns status of database, redis, and ollama services.
    """
    # Check database
    db_status = "healthy"
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    # Check Redis
    redis_status = "healthy"
    try:
        if not await redis.ping():
            redis_status = "unhealthy: ping failed"
    except Exception as e:
        redis_status = f"unhealthy: {str(e)}"
    
    # Check Ollama
    ollama_status = "healthy"
    try:
        if not await ollama.health_check():
            ollama_status = "unhealthy: service unavailable"
    except Exception as e:
        ollama_status = f"unhealthy: {str(e)}"
    
    # Overall status
    overall_status = "healthy"
    if "unhealthy" in db_status or "unhealthy" in redis_status or "unhealthy" in ollama_status:
        overall_status = "degraded"
    
    return HealthCheck(
        status=overall_status,
        version=settings.app_version,
        database=db_status,
        redis=redis_status,
        ollama=ollama_status,
        timestamp=datetime.utcnow()
    )
