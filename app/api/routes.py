from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.schemas import (
    StudentQuery, TeacherResponse, SessionHistory,
    SessionInfo, ChatMessage, UserProfileSchema
)
from app.models.database import ChatSession, Message, UserProfile
from app.services.chatbot_service import ChatbotService
from app.services.ollama_service import get_ollama, OllamaService
from app.db.redis_client import get_redis, RedisClient
from app.db.session import get_db

router = APIRouter(prefix="/api/v1", tags=["chatbot"])


@router.post("/query", response_model=TeacherResponse)
async def ask_question(
    query: StudentQuery,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    ollama: OllamaService = Depends(get_ollama)
):
    """
    Process student query and return teacher response.
    Target latency: <800ms
    """
    chatbot = ChatbotService(db, redis, ollama)
    response = await chatbot.process_query(query)
    return response


@router.post("/query/stream")
async def ask_question_stream(
    query: StudentQuery,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis),
    ollama: OllamaService = Depends(get_ollama)
):
    """
    Stream teacher response for better perceived performance.
    Uses Server-Sent Events (SSE).
    """
    chatbot = ChatbotService(db, redis, ollama)
    
    return StreamingResponse(
        chatbot.process_query_stream(query),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/session/{session_id}", response_model=SessionHistory)
async def get_session_history(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get complete session history with all messages."""
    # Get session
    stmt = select(ChatSession).where(ChatSession.session_id == session_id)
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Get messages
    stmt = (
        select(Message)
        .where(Message.session_id == session_id)
        .order_by(Message.created_at)
    )
    result = await db.execute(stmt)
    messages = result.scalars().all()
    
    return SessionHistory(
        session=SessionInfo.model_validate(session),
        messages=[ChatMessage.model_validate(msg) for msg in messages]
    )


@router.get("/user/{user_id}/sessions", response_model=list[SessionInfo])
async def get_user_sessions(
    user_id: str,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Get user's recent sessions."""
    stmt = (
        select(ChatSession)
        .where(ChatSession.user_id == user_id)
        .order_by(desc(ChatSession.last_activity))
        .limit(limit)
    )
    result = await db.execute(stmt)
    sessions = result.scalars().all()
    
    return [SessionInfo.model_validate(session) for session in sessions]


@router.get("/user/{user_id}/profile", response_model=UserProfileSchema)
async def get_user_profile(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    redis: RedisClient = Depends(get_redis)
):
    """Get user learning profile."""
    # Try cache first
    cached = await redis.get_cached_profile(user_id)
    if cached:
        return UserProfileSchema(**cached)
    
    # Get from database
    stmt = select(UserProfile).where(UserProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found"
        )
    
    return UserProfileSchema.model_validate(profile)


@router.delete("/session/{session_id}")
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a session and all its messages."""
    stmt = select(ChatSession).where(ChatSession.session_id == session_id)
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    await db.delete(session)
    await db.commit()
    
    return {"message": "Session deleted successfully"}
