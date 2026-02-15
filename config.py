"""
Configuration management for the Product Launch Intelligence System.
Loads settings from environment variables with validation.
"""
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional, List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=False
    )
    
    # Application
    app_name: str = "Product Launch Intelligence System"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/product_launch_intelligence"
    database_pool_size: int = 20
    database_max_overflow: int = 10
    database_pool_timeout: int = 30
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_ttl: int = 3600
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_task_timeout: int = 300
    
    # FAISS
    faiss_index_path: str = "./data/faiss_index"
    faiss_dimension: int = 384
    
    # External APIs
    newsapi_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    
    # Authentication
    jwt_secret_key: str = "change_this_in_production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 1440
    api_key_header: str = "X-API-Key"
    
    # Models
    embedding_model: str = "all-MiniLM-L6-v2"
    sentiment_model: str = "distilbert-base-uncased-finetuned-sst-2-english"
    spacy_model: str = "en_core_web_sm"
    
    # Agent Configuration
    max_reflection_iterations: int = 3
    agent_timeout_seconds: int = 180
    market_intelligence_lookback_days: int = 90
    consumer_insight_sample_size: int = 1000
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    rate_limit_burst: int = 10
    
    # Performance
    enable_caching: bool = True
    cache_news_ttl: int = 3600
    cache_trends_ttl: int = 21600
    
    # Security
    enable_https: bool = False
    encrypt_data_at_rest: bool = False
    password_hash_algorithm: str = "bcrypt"
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
