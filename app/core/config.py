from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = "Educational Chatbot"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: str = "development"
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    redis_url: str
    
    # Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_main_model: str = "qwen2.5:14b-instruct-q4_K_M"
    ollama_embedding_model: str = "nomic-embed-text"
    ollama_summarizer_model: str = "qwen2.5:3b-instruct"
    ollama_classifier_model: str = "llama3.2:1b-instruct"
    
    # Model Settings
    max_context_tokens: int = 2000
    max_response_tokens: int = 500
    temperature: float = 0.7
    top_p: float = 0.9
    
    # Memory Settings
    hot_storage_ttl: int = 172800  # 48 hours
    session_summary_interval: int = 10
    recent_messages_count: int = 10
    relevant_history_count: int = 3
    similarity_threshold: float = 0.7
    
    # S3 Settings
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    s3_bucket_name: str = "edubot-archives"
    
    # Cache Settings
    cache_user_profile_ttl: int = 86400  # 24 hours
    cache_common_questions_ttl: int = 300  # 5 minutes
    
    # Performance Settings
    db_pool_size: int = 10
    db_max_overflow: int = 50
    redis_pool_size: int = 100
    concurrent_request_limit: int = 25
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
