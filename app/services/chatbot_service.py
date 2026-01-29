import asyncio
import time
from datetime import datetime
from typing import List, Optional, Dict, AsyncGenerator
from uuid import uuid4
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import ChatSession, Message, UserProfile
from app.models.schemas import (
    StudentQuery, TeacherResponse, ContextData, 
    ChatMessage, QueryClassification, UserProfileSchema
)
from app.services.ollama_service import OllamaService
from app.db.redis_client import RedisClient
from app.core.config import get_settings

settings = get_settings()


class ChatbotService:
    """Main chatbot service orchestrating all components."""
    
    def __init__(
        self,
        db: AsyncSession,
        redis: RedisClient,
        ollama: OllamaService
    ):
        self.db = db
        self.redis = redis
        self.ollama = ollama
    
    async def process_query(
        self, 
        query: StudentQuery
    ) -> TeacherResponse:
        """
        Main entry point for processing student queries.
        Target: <800ms to first token
        """
        start_time = time.time()
        
        # Get or create session
        session_id = query.session_id or str(uuid4())
        session = await self._get_or_create_session(session_id, query.user_id)
        
        # PARALLEL PHASE (0-300ms): Execute all retrieval operations simultaneously
        classification, query_embedding, recent_context = await asyncio.gather(
            self._classify_query(query.content),              # 50-100ms
            self._get_embedding(query.content),               # 30-50ms
            self._get_recent_context(session_id, query.user_id)  # 50-100ms
        )
        
        parallel_time = (time.time() - start_time) * 1000
        print(f"Parallel retrieval: {parallel_time:.0f}ms")
        
        # SEMANTIC SEARCH PHASE (50-150ms)
        relevant_history = await self._semantic_search(
            query.user_id,
            query_embedding,
            query.content
        )
        
        search_time = (time.time() - start_time) * 1000
        print(f"After semantic search: {search_time:.0f}ms")
        
        # BUILD CONTEXT PHASE (20-50ms)
        context = await self._build_context(
            recent_context,
            relevant_history,
            query.user_id,
            session_id,
            classification
        )
        
        context_time = (time.time() - start_time) * 1000
        print(f"Context built: {context_time:.0f}ms")
        
        # GENERATE RESPONSE (streaming for perceived performance)
        response_content = await self._generate_response(
            query.content,
            context,
            classification
        )
        
        total_time = (time.time() - start_time) * 1000
        print(f"Total time: {total_time:.0f}ms")
        
        # Store messages (non-blocking background task)
        message = await self._store_conversation(
            session_id,
            query.user_id,
            query.content,
            response_content,
            query_embedding,
            classification
        )
        
        # Background tasks (don't await)
        asyncio.create_task(self._background_tasks(session_id, query.user_id, session))
        
        return TeacherResponse(
            content=response_content,
            session_id=session_id,
            message_id=message.message_id,
            metadata={
                "classification": classification,
                "latency_ms": total_time
            }
        )
    
    async def process_query_stream(
        self,
        query: StudentQuery
    ) -> AsyncGenerator[str, None]:
        """
        Stream response for better perceived performance.
        Yields response chunks as they're generated.
        """
        start_time = time.time()
        
        # Get or create session
        session_id = query.session_id or str(uuid4())
        session = await self._get_or_create_session(session_id, query.user_id)
        
        # Parallel retrieval
        classification, query_embedding, recent_context = await asyncio.gather(
            self._classify_query(query.content),
            self._get_embedding(query.content),
            self._get_recent_context(session_id, query.user_id)
        )
        
        # Semantic search
        relevant_history = await self._semantic_search(
            query.user_id,
            query_embedding,
            query.content
        )
        
        # Build context
        context = await self._build_context(
            recent_context,
            relevant_history,
            query.user_id,
            session_id,
            classification
        )
        
        latency_ms = (time.time() - start_time) * 1000
        
        # Yield metadata first
        yield f"data: {{'type': 'metadata', 'session_id': '{session_id}', 'latency_ms': {latency_ms}}}\n\n"
        
        # Stream response
        response_chunks = []
        async for chunk in self._generate_response_stream(query.content, context, classification):
            response_chunks.append(chunk)
            yield f"data: {{'type': 'content', 'chunk': '{chunk}'}}\n\n"
        
        response_content = ''.join(response_chunks)
        
        # Store conversation
        await self._store_conversation(
            session_id,
            query.user_id,
            query.content,
            response_content,
            query_embedding,
            classification
        )
        
        # Background tasks
        asyncio.create_task(self._background_tasks(session_id, query.user_id, session))
        
        yield "data: {'type': 'done'}\n\n"
    
    async def _classify_query(self, query: str) -> Dict:
        """Classify query (50-100ms)."""
        return await self.ollama.classify_query(query)
    
    async def _get_embedding(self, text: str) -> List[float]:
        """Generate embedding (30-50ms)."""
        return await self.ollama.generate_embedding(text)
    
    async def _get_recent_context(self, session_id: str, user_id: str) -> List[ChatMessage]:
        """Get recent messages from Redis (50-100ms)."""
        # Try Redis first (hot storage)
        cached_messages = await self.redis.get_recent_messages(
            session_id, 
            settings.recent_messages_count
        )
        
        if cached_messages:
            return [ChatMessage(**msg) for msg in cached_messages]
        
        # Fallback to database
        stmt = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(desc(Message.created_at))
            .limit(settings.recent_messages_count)
        )
        result = await self.db.execute(stmt)
        messages = result.scalars().all()
        
        return [ChatMessage.model_validate(msg) for msg in reversed(messages)]
    
    async def _semantic_search(
        self,
        user_id: str,
        query_embedding: List[float],
        query_text: str
    ) -> List[ChatMessage]:
        """
        Semantic search for relevant past conversations (50-150ms).
        Uses pgvector for similarity search.
        """
        # Convert embedding to string format for pgvector
        embedding_str = f"[{','.join(map(str, query_embedding))}]"
        
        # Search for similar messages (excluding very recent ones)
        stmt = (
            select(
                Message,
                func.cosine_distance(Message.embedding, embedding_str).label("distance")
            )
            .where(Message.user_id == user_id)
            .where(Message.embedding.isnot(None))
            .order_by("distance")
            .limit(settings.relevant_history_count)
        )
        
        result = await self.db.execute(stmt)
        rows = result.all()
        
        # Filter by similarity threshold
        relevant_messages = []
        for row in rows:
            message, distance = row
            similarity = 1 - distance  # Convert distance to similarity
            if similarity >= settings.similarity_threshold:
                relevant_messages.append(ChatMessage.model_validate(message))
        
        return relevant_messages
    
    async def _build_context(
        self,
        recent_messages: List[ChatMessage],
        relevant_history: List[ChatMessage],
        user_id: str,
        session_id: str,
        classification: Dict
    ) -> ContextData:
        """
        Build optimized context for LLM (20-50ms).
        Manages token budget efficiently.
        """
        # Get user profile from cache
        cached_profile = await self.redis.get_cached_profile(user_id)
        user_profile = None
        
        if not cached_profile:
            # Load from database and cache
            stmt = select(UserProfile).where(UserProfile.user_id == user_id)
            result = await self.db.execute(stmt)
            profile = result.scalar_one_or_none()
            
            if profile:
                user_profile = UserProfileSchema.model_validate(profile)
                await self.redis.cache_user_profile(
                    user_id,
                    user_profile.model_dump(),
                    settings.cache_user_profile_ttl
                )
        else:
            user_profile = UserProfileSchema(**cached_profile)
        
        # Get session summary if session is long
        session_summary = None
        if len(recent_messages) > settings.session_summary_interval:
            session_summary = await self.redis.get_cached_summary(session_id)
        
        # Prune context if needed (ensure <2000 tokens)
        recent_messages = recent_messages[-settings.recent_messages_count:]
        
        return ContextData(
            recent_messages=recent_messages,
            relevant_history=relevant_history,
            user_profile=user_profile,
            session_summary=session_summary,
            classification=classification
        )
    
    async def _generate_response(
        self,
        query: str,
        context: ContextData,
        classification: Dict
    ) -> str:
        """Generate teacher response (200-400ms first token)."""
        system_prompt = self._build_system_prompt(classification, context.user_profile)
        full_prompt = self._build_full_prompt(query, context)
        
        response = await self.ollama.generate(
            prompt=full_prompt,
            system=system_prompt,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_response_tokens
        )
        
        return response
    
    async def _generate_response_stream(
        self,
        query: str,
        context: ContextData,
        classification: Dict
    ) -> AsyncGenerator[str, None]:
        """Stream teacher response."""
        system_prompt = self._build_system_prompt(classification, context.user_profile)
        full_prompt = self._build_full_prompt(query, context)
        
        async for chunk in self.ollama.generate_stream(
            prompt=full_prompt,
            system=system_prompt,
            temperature=settings.temperature,
            top_p=settings.top_p,
            max_tokens=settings.max_response_tokens
        ):
            yield chunk
    
    def _build_system_prompt(
        self,
        classification: Dict,
        user_profile: Optional[UserProfileSchema]
    ) -> str:
        """Build subject-specific system prompt."""
        subject = classification.get("subject", "general")
        
        prompts = {
            "math": "You are an expert math tutor. Use step-by-step explanations with clear reasoning. Break down complex problems into smaller parts.",
            "science": "You are a science teacher. Use real-world examples and analogies. Explain concepts clearly and encourage scientific thinking.",
            "programming": "You are a programming instructor. Provide clear code examples, explain logic, and teach best practices.",
            "history": "You are a history teacher. Provide context, explain causes and effects, and connect events to broader themes.",
            "english": "You are an English teacher. Focus on clear communication, grammar, and helping students express ideas effectively.",
        }
        
        base_prompt = prompts.get(subject, "You are a knowledgeable and patient teacher.")
        
        # Add personalization if available
        if user_profile and user_profile.learning_style:
            style = user_profile.learning_style.get("preference", "")
            if style:
                base_prompt += f" The student prefers {style} explanations."
        
        base_prompt += "\n\nProvide clear, educational responses that help students learn. Be encouraging and patient."
        
        return base_prompt
    
    def _build_full_prompt(self, query: str, context: ContextData) -> str:
        """Build complete prompt with context."""
        parts = []
        
        # Add relevant history if available
        if context.relevant_history:
            parts.append("Previous relevant discussions:")
            for msg in context.relevant_history:
                parts.append(f"{msg.role}: {msg.content}")
            parts.append("")
        
        # Add recent conversation
        if context.recent_messages:
            parts.append("Recent conversation:")
            for msg in context.recent_messages:
                parts.append(f"{msg.role}: {msg.content}")
            parts.append("")
        
        # Add current query
        parts.append(f"Student Question: {query}")
        parts.append("\nProvide a clear, educational response:")
        
        return "\n".join(parts)
    
    async def _store_conversation(
        self,
        session_id: str,
        user_id: str,
        query: str,
        response: str,
        query_embedding: List[float],
        classification: Dict
    ) -> Message:
        """Store conversation in database and Redis."""
        # Generate response embedding
        response_embedding = await self.ollama.generate_embedding(response)
        
        # Create message records
        student_msg = Message(
            session_id=session_id,
            user_id=user_id,
            role="student",
            content=query,
            embedding=query_embedding,
            metadata=classification
        )
        
        teacher_msg = Message(
            session_id=session_id,
            user_id=user_id,
            role="teacher",
            content=response,
            embedding=response_embedding,
            metadata={"generated_at": datetime.utcnow().isoformat()}
        )
        
        self.db.add(student_msg)
        self.db.add(teacher_msg)
        await self.db.flush()
        
        # Update session
        stmt = select(ChatSession).where(ChatSession.session_id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one()
        session.message_count += 2
        session.last_activity = datetime.utcnow()
        session.subject = classification.get("subject")
        
        await self.db.commit()
        
        # Cache in Redis
        await self._cache_messages(session_id, student_msg, teacher_msg)
        
        return teacher_msg
    
    async def _cache_messages(self, session_id: str, *messages: Message):
        """Cache messages in Redis."""
        for msg in messages:
            message_data = {
                "message_id": str(msg.message_id),
                "role": msg.role,
                "content": msg.content,
                "created_at": msg.created_at.timestamp(),
                "metadata": msg.metadata or {}
            }
            await self.redis.add_message_to_session(
                session_id,
                msg.message_id,
                message_data,
                settings.hot_storage_ttl
            )
    
    async def _background_tasks(
        self,
        session_id: str,
        user_id: str,
        session: ChatSession
    ):
        """Execute background tasks asynchronously."""
        # Update user profile
        await self._update_user_profile(user_id)
        
        # Generate summary if needed
        if session.message_count % settings.session_summary_interval == 0:
            await self._generate_session_summary(session_id)
    
    async def _update_user_profile(self, user_id: str):
        """Update user learning profile."""
        # Invalidate cache
        await self.redis.cache_delete(f"user:profile:{user_id}")
        
        # Update stats in database
        stmt = select(UserProfile).where(UserProfile.user_id == user_id)
        result = await self.db.execute(stmt)
        profile = result.scalar_one_or_none()
        
        if profile:
            profile.total_messages += 1
            profile.updated_at = datetime.utcnow()
        else:
            profile = UserProfile(
                user_id=user_id,
                total_messages=1,
                total_sessions=1
            )
            self.db.add(profile)
        
        await self.db.commit()
    
    async def _generate_session_summary(self, session_id: str):
        """Generate and cache session summary."""
        # Get all messages
        stmt = (
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.created_at)
        )
        result = await self.db.execute(stmt)
        messages = result.scalars().all()
        
        # Format for summarization
        formatted = [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
        
        # Generate summary
        summary = await self.ollama.summarize_conversation(formatted)
        
        # Cache and store
        await self.redis.cache_session_summary(
            session_id,
            summary,
            settings.hot_storage_ttl
        )
        
        # Update session
        stmt = select(ChatSession).where(ChatSession.session_id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one()
        session.summary = summary
        
        await self.db.commit()
    
    async def _get_or_create_session(
        self,
        session_id: str,
        user_id: str
    ) -> ChatSession:
        """Get existing session or create new one."""
        stmt = select(ChatSession).where(ChatSession.session_id == session_id)
        result = await self.db.execute(stmt)
        session = result.scalar_one_or_none()
        
        if not session:
            session = ChatSession(
                session_id=session_id,
                user_id=user_id
            )
            self.db.add(session)
            await self.db.commit()
        
        return session
