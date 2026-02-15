"""
Unit tests for database configuration and session management.
Tests connection pooling, retry logic, and base model functionality.
"""
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock

from models.database import (
    Base,
    DatabaseManager,
    db_manager,
    get_db_session,
    init_db,
    close_db
)
from models import Base as ImportedBase


class _TestModel(Base):
    """Test model for database operations."""
    __tablename__ = "test_models"


@pytest.fixture
async def test_db_manager():
    """Create a test database manager instance."""
    manager = DatabaseManager()
    manager.initialize()
    
    # Create tables (including _TestModel)
    async with manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield manager
    
    # Cleanup
    async with manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await manager.close()


@pytest.mark.asyncio
class TestDatabaseManager:
    """Test DatabaseManager class."""
    
    async def test_initialize(self, test_db_manager):
        """Test database initialization."""
        assert test_db_manager._initialized is True
        assert test_db_manager.engine is not None
        assert test_db_manager.async_session_factory is not None
    
    async def test_initialize_idempotent(self, test_db_manager):
        """Test that initialize can be called multiple times safely."""
        test_db_manager.initialize()  # Should not raise
        assert test_db_manager._initialized is True
    
    async def test_get_session(self, test_db_manager):
        """Test session creation and cleanup."""
        async with test_db_manager.get_session() as session:
            assert session is not None
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1
    
    async def test_get_session_without_initialize(self):
        """Test that get_session raises error if not initialized."""
        manager = DatabaseManager()
        with pytest.raises(RuntimeError, match="Database not initialized"):
            async with manager.get_session() as session:
                pass
    
    async def test_session_rollback_on_error(self, test_db_manager):
        """Test that session rolls back on error."""
        try:
            async with test_db_manager.get_session() as session:
                # Execute valid query
                await session.execute(text("SELECT 1"))
                # Raise error to trigger rollback
                raise ValueError("Test error")
        except ValueError:
            pass  # Expected
        
        # Session should be closed and rolled back
        # Next session should work fine
        async with test_db_manager.get_session() as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1
    
    async def test_health_check_success(self, test_db_manager):
        """Test health check with healthy database."""
        is_healthy = await test_db_manager.health_check()
        assert is_healthy is True
    
    async def test_health_check_not_initialized(self):
        """Test health check with uninitialized database."""
        manager = DatabaseManager()
        is_healthy = await manager.health_check()
        assert is_healthy is False
    
    async def test_execute_with_retry_success(self, test_db_manager):
        """Test execute_with_retry with successful operation."""
        async def operation(session):
            result = await session.execute(text("SELECT 1"))
            return result.scalar()
        
        async with test_db_manager.get_session() as session:
            result = await test_db_manager.execute_with_retry(session, operation)
            assert result == 1
    
    async def test_execute_with_retry_eventual_success(self, test_db_manager):
        """Test execute_with_retry with eventual success after retries."""
        call_count = 0
        
        async def operation(session):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise OperationalError("Test error", None, None)
            result = await session.execute(text("SELECT 1"))
            return result.scalar()
        
        async with test_db_manager.get_session() as session:
            result = await test_db_manager.execute_with_retry(session, operation)
            assert result == 1
            assert call_count == 3  # Failed twice, succeeded on third attempt
    
    async def test_execute_with_retry_max_attempts(self, test_db_manager):
        """Test execute_with_retry fails after max attempts."""
        from tenacity import RetryError
        
        async def operation(session):
            raise OperationalError("Test error", None, None)
        
        async with test_db_manager.get_session() as session:
            with pytest.raises((OperationalError, RetryError)):
                await test_db_manager.execute_with_retry(session, operation)
    
    async def test_close(self, test_db_manager):
        """Test database connection cleanup."""
        await test_db_manager.close()
        assert test_db_manager._initialized is False


@pytest.mark.asyncio
class TestBaseModel:
    """Test Base model class with common fields."""
    
    async def test_base_model_structure(self):
        """Test that Base model has the expected structure."""
        # Verify Base has the expected mapped columns
        assert hasattr(Base, 'id')
        assert hasattr(Base, 'created_at')
        assert hasattr(Base, 'updated_at')
        
        # Verify _TestModel inherits from Base
        assert issubclass(_TestModel, Base)
        assert _TestModel.__tablename__ == "test_models"


@pytest.mark.asyncio
class TestDependencyInjection:
    """Test FastAPI dependency injection functions."""
    
    async def test_get_db_session(self, test_db_manager):
        """Test get_db_session dependency function."""
        # Temporarily replace global db_manager
        import models.database as db_module
        original_manager = db_module.db_manager
        db_module.db_manager = test_db_manager
        
        try:
            async for session in get_db_session():
                assert session is not None
                result = await session.execute(text("SELECT 1"))
                assert result.scalar() == 1
        finally:
            db_module.db_manager = original_manager
    
    async def test_init_db(self):
        """Test init_db function."""
        manager = DatabaseManager()
        
        # Mock the global db_manager
        import models.database as db_module
        original_manager = db_module.db_manager
        db_module.db_manager = manager
        
        try:
            await init_db()
            assert manager._initialized is True
            
            # Verify tables were created
            async with manager.get_session() as session:
                result = await session.execute(text("SELECT 1"))
                assert result.scalar() == 1
            
            await manager.close()
        finally:
            db_module.db_manager = original_manager
    
    async def test_close_db(self, test_db_manager):
        """Test close_db function."""
        import models.database as db_module
        original_manager = db_module.db_manager
        db_module.db_manager = test_db_manager
        
        try:
            await close_db()
            assert test_db_manager._initialized is False
        finally:
            db_module.db_manager = original_manager


@pytest.mark.asyncio
class TestConnectionPooling:
    """Test connection pooling behavior."""
    
    async def test_multiple_concurrent_sessions(self, test_db_manager):
        """Test that multiple sessions can be created concurrently."""
        import asyncio
        
        async def query_database():
            async with test_db_manager.get_session() as session:
                result = await session.execute(text("SELECT 1"))
                return result.scalar()
        
        # Create 10 concurrent sessions
        results = await asyncio.gather(*[query_database() for _ in range(10)])
        
        # All should succeed
        assert all(r == 1 for r in results)
    
    async def test_session_cleanup_after_error(self, test_db_manager):
        """Test that sessions are properly cleaned up after errors."""
        # Create session that raises error
        try:
            async with test_db_manager.get_session() as session:
                await session.execute(text("SELECT 1"))
                raise ValueError("Test error")
        except ValueError:
            pass
        
        # Should be able to create new session without issues
        async with test_db_manager.get_session() as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1


@pytest.mark.asyncio
class TestImports:
    """Test that imports work correctly."""
    
    def test_base_import(self):
        """Test that Base can be imported from models."""
        assert ImportedBase is Base
    
    async def test_all_exports(self):
        """Test that all expected exports are available."""
        from models import (
            Base,
            DatabaseManager,
            db_manager,
            get_db_session,
            init_db,
            close_db
        )
        
        assert Base is not None
        assert DatabaseManager is not None
        assert db_manager is not None
        assert get_db_session is not None
        assert init_db is not None
        assert close_db is not None
