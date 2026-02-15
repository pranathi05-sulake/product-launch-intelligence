"""
Database configuration and session management for Product Launch Intelligence System.
Implements async SQLAlchemy with connection pooling, retry logic, and base models.
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import NullPool, QueuePool
from sqlalchemy import DateTime, Integer, event
from sqlalchemy.exc import OperationalError, DBAPIError
from datetime import datetime, timezone
from typing import AsyncGenerator
from contextlib import asynccontextmanager
import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class Base(DeclarativeBase):
    """
    Base class for all database models.
    Provides common fields: id, created_at, updated_at.
    """
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )


class DatabaseManager:
    """
    Manages database connections with pooling and retry logic.
    Implements async SQLAlchemy with proper connection lifecycle management.
    """
    
    def __init__(self):
        """Initialize database engine and session factory."""
        self.engine = None
        self.async_session_factory = None
        self._initialized = False
    
    def initialize(self):
        """
        Initialize database engine with connection pooling.
        
        Connection Pool Configuration:
        - pool_size: Maximum number of permanent connections
        - max_overflow: Maximum number of temporary connections beyond pool_size
        - pool_timeout: Seconds to wait before giving up on getting a connection
        - pool_pre_ping: Verify connections before using them
        - pool_recycle: Recycle connections after this many seconds (prevents stale connections)
        """
        if self._initialized:
            logger.warning("Database already initialized")
            return
        
        # Configure connection pool based on environment
        if settings.environment == "test":
            # Use NullPool for testing to avoid connection issues
            poolclass = NullPool
            pool_kwargs = {}
        else:
            # Use QueuePool for production with connection pooling
            poolclass = QueuePool
            pool_kwargs = {
                "pool_size": settings.database_pool_size,
                "max_overflow": settings.database_max_overflow,
                "pool_timeout": settings.database_pool_timeout,
                "pool_pre_ping": True,  # Verify connections before use
                "pool_recycle": 3600,   # Recycle connections after 1 hour
            }
        
        # Create async engine
        self.engine = create_async_engine(
            settings.database_url,
            echo=settings.debug,
            poolclass=poolclass,
            **pool_kwargs
        )
        
        # Create session factory
        self.async_session_factory = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False,  # Prevent lazy loading issues after commit
            autoflush=False,         # Manual control over flushing
            autocommit=False         # Explicit transaction control
        )
        
        # Register event listeners
        self._register_event_listeners()
        
        self._initialized = True
        logger.info(
            f"Database initialized: {settings.database_url.split('@')[-1]} "
            f"(pool_size={pool_kwargs.get('pool_size', 'N/A')})"
        )
    
    def _register_event_listeners(self):
        """Register SQLAlchemy event listeners for connection management."""
        
        @event.listens_for(self.engine.sync_engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            """Log new database connections."""
            logger.debug("New database connection established")
        
        @event.listens_for(self.engine.sync_engine, "close")
        def receive_close(dbapi_conn, connection_record):
            """Log database connection closures."""
            logger.debug("Database connection closed")
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Get database session with automatic cleanup.
        
        Usage:
            async with db_manager.get_session() as session:
                result = await session.execute(query)
                await session.commit()
        
        Yields:
            AsyncSession: Database session
        
        Raises:
            RuntimeError: If database not initialized
        """
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call initialize() first.")
        
        session = self.async_session_factory()
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Session error, rolling back: {e}")
            raise
        finally:
            await session.close()
    
    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((OperationalError, DBAPIError)),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    async def execute_with_retry(self, session: AsyncSession, operation):
        """
        Execute database operation with exponential backoff retry logic.
        
        Retry Strategy:
        - Maximum 5 attempts
        - Exponential backoff: 1s, 2s, 4s, 8s, 10s
        - Only retries on OperationalError and DBAPIError
        
        Args:
            session: Database session
            operation: Async callable to execute
        
        Returns:
            Result of the operation
        
        Raises:
            OperationalError: If all retry attempts fail
            DBAPIError: If all retry attempts fail
        """
        try:
            return await operation(session)
        except (OperationalError, DBAPIError) as e:
            logger.error(f"Database operation failed: {e}")
            raise
    
    async def health_check(self) -> bool:
        """
        Check database connectivity.
        
        Returns:
            bool: True if database is accessible, False otherwise
        """
        if not self._initialized:
            return False
        
        try:
            from sqlalchemy import text
            async with self.get_session() as session:
                await session.execute(text("SELECT 1"))
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    async def close(self):
        """Close database engine and cleanup connections."""
        if self.engine:
            await self.engine.dispose()
            logger.info("Database connections closed")
            self._initialized = False


# Global database manager instance
db_manager = DatabaseManager()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency injection function for FastAPI.
    
    Usage in FastAPI:
        @app.get("/items")
        async def get_items(session: AsyncSession = Depends(get_db_session)):
            result = await session.execute(select(Item))
            return result.scalars().all()
    
    Yields:
        AsyncSession: Database session
    """
    async with db_manager.get_session() as session:
        yield session


async def init_db():
    """
    Initialize database and create all tables.
    Should be called on application startup.
    """
    db_manager.initialize()
    
    # Create all tables
    async with db_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    logger.info("Database tables created")


async def close_db():
    """
    Close database connections.
    Should be called on application shutdown.
    """
    await db_manager.close()
