from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class MessageBase(BaseModel):
    """Base message schema."""
    content: str = Field(..., min_length=1, max_length=5000)


class StudentQuery(MessageBase):
    """Student query request."""
    user_id: str = Field(..., min_length=1, max_length=255)
    session_id: Optional[str] = None


class TeacherResponse(BaseModel):
    """Teacher response."""
    content: str
    session_id: str
    message_id: int
    tokens_used: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class ChatMessage(BaseModel):
    """Chat message representation."""
    message_id: int
    role: str
    content: str
    created_at: datetime
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class SessionInfo(BaseModel):
    """Session information."""
    session_id: str
    user_id: str
    subject: Optional[str] = None
    created_at: datetime
    last_activity: datetime
    message_count: int
    is_active: bool
    summary: Optional[str] = None
    
    class Config:
        from_attributes = True


class SessionHistory(BaseModel):
    """Complete session history."""
    session: SessionInfo
    messages: List[ChatMessage]


class UserProfileSchema(BaseModel):
    """User learning profile."""
    user_id: str
    learning_style: Optional[Dict[str, Any]] = None
    weak_topics: Optional[List[str]] = None
    strong_topics: Optional[List[str]] = None
    preference_summary: Optional[str] = None
    total_messages: int = 0
    total_sessions: int = 0
    updated_at: datetime
    
    class Config:
        from_attributes = True


class QueryClassification(BaseModel):
    """Classification result for a query."""
    subject: str
    difficulty: str  # basic, intermediate, advanced
    requires_examples: bool
    estimated_complexity: str  # simple, medium, complex


class ContextData(BaseModel):
    """Context data for LLM."""
    recent_messages: List[ChatMessage]
    relevant_history: List[ChatMessage]
    user_profile: Optional[UserProfileSchema] = None
    session_summary: Optional[str] = None
    classification: Optional[QueryClassification] = None


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    version: str
    database: str
    redis: str
    ollama: str
    timestamp: datetime
