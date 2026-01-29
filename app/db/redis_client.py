import json
from typing import Optional, List, Any
from redis.asyncio import Redis, ConnectionPool
from app.core.config import get_settings

settings = get_settings()


class RedisClient:
    """Redis client for hot storage and caching."""
    
    def __init__(self):
        self.pool: Optional[ConnectionPool] = None
        self.client: Optional[Redis] = None
    
    async def connect(self):
        """Initialize Redis connection pool."""
        self.pool = ConnectionPool.from_url(
            settings.redis_url,
            max_connections=settings.redis_pool_size,
            decode_responses=True,
        )
        self.client = Redis(connection_pool=self.pool)
        
    async def disconnect(self):
        """Close Redis connections."""
        if self.client:
            await self.client.close()
        if self.pool:
            await self.pool.disconnect()
    
    # Session Management
    async def set_session_metadata(self, session_id: str, data: dict, ttl: int = None):
        """Store session metadata."""
        key = f"chat:session:{session_id}"
        await self.client.hset(key, mapping=data)
        if ttl:
            await self.client.expire(key, ttl)
    
    async def get_session_metadata(self, session_id: str) -> Optional[dict]:
        """Get session metadata."""
        key = f"chat:session:{session_id}"
        data = await self.client.hgetall(key)
        return data if data else None
    
    # Message Management
    async def add_message_to_session(
        self, 
        session_id: str, 
        message_id: int, 
        message_data: dict,
        ttl: int = None
    ):
        """Add message to session sorted set and store message data."""
        # Add to sorted set (by timestamp)
        messages_key = f"chat:messages:{session_id}"
        timestamp = message_data.get('created_at', 0)
        await self.client.zadd(messages_key, {str(message_id): timestamp})
        
        # Store message data
        message_key = f"chat:message:{message_id}"
        await self.client.hset(message_key, mapping=message_data)
        
        if ttl:
            await self.client.expire(messages_key, ttl)
            await self.client.expire(message_key, ttl)
    
    async def get_recent_messages(
        self, 
        session_id: str, 
        count: int = 10
    ) -> List[dict]:
        """Get recent messages from a session."""
        messages_key = f"chat:messages:{session_id}"
        
        # Get last N message IDs
        message_ids = await self.client.zrevrange(messages_key, 0, count - 1)
        
        if not message_ids:
            return []
        
        # Fetch message data
        messages = []
        for msg_id in message_ids:
            message_key = f"chat:message:{msg_id}"
            msg_data = await self.client.hgetall(message_key)
            if msg_data:
                messages.append(msg_data)
        
        return list(reversed(messages))  # Return in chronological order
    
    # User Profile Caching
    async def cache_user_profile(self, user_id: str, profile_data: dict, ttl: int = None):
        """Cache user profile."""
        key = f"user:profile:{user_id}"
        await self.client.set(key, json.dumps(profile_data))
        if ttl:
            await self.client.expire(key, ttl)
    
    async def get_cached_profile(self, user_id: str) -> Optional[dict]:
        """Get cached user profile."""
        key = f"user:profile:{user_id}"
        data = await self.client.get(key)
        return json.loads(data) if data else None
    
    # Recent Topics
    async def add_recent_topic(self, user_id: str, topic: str, max_topics: int = 10):
        """Add topic to user's recent topics list."""
        key = f"user:recent_topics:{user_id}"
        await self.client.lpush(key, topic)
        await self.client.ltrim(key, 0, max_topics - 1)
        await self.client.expire(key, settings.hot_storage_ttl)
    
    async def get_recent_topics(self, user_id: str) -> List[str]:
        """Get user's recent topics."""
        key = f"user:recent_topics:{user_id}"
        topics = await self.client.lrange(key, 0, -1)
        return topics
    
    # Session Summary Caching
    async def cache_session_summary(self, session_id: str, summary: str, ttl: int = None):
        """Cache session summary."""
        key = f"summary:{session_id}"
        await self.client.set(key, summary)
        if ttl:
            await self.client.expire(key, ttl)
    
    async def get_cached_summary(self, session_id: str) -> Optional[str]:
        """Get cached session summary."""
        key = f"summary:{session_id}"
        return await self.client.get(key)
    
    # Generic Cache
    async def cache_set(self, key: str, value: Any, ttl: int = None):
        """Generic cache set."""
        await self.client.set(key, json.dumps(value))
        if ttl:
            await self.client.expire(key, ttl)
    
    async def cache_get(self, key: str) -> Optional[Any]:
        """Generic cache get."""
        data = await self.client.get(key)
        return json.loads(data) if data else None
    
    async def cache_delete(self, key: str):
        """Delete cache key."""
        await self.client.delete(key)
    
    # Health Check
    async def ping(self) -> bool:
        """Check Redis connection."""
        try:
            return await self.client.ping()
        except Exception:
            return False


# Global Redis client instance
redis_client = RedisClient()


async def get_redis() -> RedisClient:
    """Dependency for getting Redis client."""
    return redis_client
