from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Float, DateTime, Text, JSON, Index, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


class ChatSession(Base):
    """Represents a conversation session between student and chatbot."""
    
    __tablename__ = "chat_sessions"
    
    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    subject: Mapped[Optional[str]] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_activity: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    summary: Mapped[Optional[str]] = mapped_column(Text)
    message_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)
    
    # Relationship
    messages: Mapped[list["Message"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("idx_user_time", "user_id", "created_at"),
        Index("idx_active_sessions", "user_id", "is_active"),
    )


class Message(Base):
    """Individual messages in a conversation."""
    
    __tablename__ = "messages"
    
    message_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(36), ForeignKey("chat_sessions.session_id"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # 'student' or 'teacher'
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Optional[list[float]]] = mapped_column(Vector(768))  # 768 dimensions for nomic-embed-text
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    metadata: Mapped[Optional[dict]] = mapped_column(JSON)  # Store subject, difficulty, etc.
    
    # Relationship
    session: Mapped["ChatSession"] = relationship(back_populates="messages")
    
    __table_args__ = (
        Index("idx_session_messages", "session_id", "created_at"),
        Index("idx_user_recent", "user_id", "created_at"),
        # Vector similarity index will be created via migration
    )


class UserProfile(Base):
    """User learning profile and preferences."""
    
    __tablename__ = "user_profiles"
    
    user_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    learning_style: Mapped[Optional[dict]] = mapped_column(JSON)
    weak_topics: Mapped[Optional[list]] = mapped_column(JSON)
    strong_topics: Mapped[Optional[list]] = mapped_column(JSON)
    preference_summary: Mapped[Optional[str]] = mapped_column(Text)
    total_messages: Mapped[int] = mapped_column(Integer, default=0)
    total_sessions: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index("idx_profile_updated", "updated_at"),
    )
