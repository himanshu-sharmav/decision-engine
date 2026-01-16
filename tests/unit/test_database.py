"""
Unit tests for database initialization and management.

Tests database setup, table creation, connection pooling, and error handling.
"""

import pytest
import tempfile
import os
from sqlalchemy import create_engine, inspect, text

from decision_engine.database import (
    init_database,
    drop_all_tables,
    get_engine,
    get_session_factory
)
from decision_engine.db_models import Base


@pytest.fixture
def temp_db_path():
    """Create a temporary database file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield db_path
    # Cleanup
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def temp_db_url(temp_db_path):
    """Create a temporary database URL for testing."""
    return f"sqlite:///{temp_db_path}"


class TestDatabaseInitialization:
    """Test database initialization functionality."""
    
    def test_init_database_creates_tables(self, temp_db_url):
        """
        Test that init_database creates all required tables.
        
        Requirements: 7.5
        """
        # Initialize database
        init_database(temp_db_url)
        
        # Verify tables were created
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        assert "evaluations" in tables
    
    def test_init_database_creates_indexes(self, temp_db_url):
        """
        Test that init_database creates required indexes.
        
        Requirements: 7.5
        """
        # Initialize database
        init_database(temp_db_url)
        
        # Verify indexes were created
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        indexes = inspector.get_indexes("evaluations")
        
        # Check that indexes exist
        index_columns = [idx["column_names"] for idx in indexes]
        
        # Should have indexes on input_hash, user_id, timestamp
        # Note: Primary key (evaluation_id) is automatically indexed
        assert any("input_hash" in cols for cols in index_columns)
        assert any("user_id" in cols for cols in index_columns)
        assert any("timestamp" in cols for cols in index_columns)
    
    def test_init_database_creates_constraints(self, temp_db_url):
        """
        Test that init_database creates check constraints.
        
        Requirements: 7.5
        """
        # Initialize database
        init_database(temp_db_url)
        
        # Verify constraints by trying to insert invalid data
        engine = create_engine(temp_db_url)
        
        with engine.connect() as conn:
            # Try to insert invalid decision value
            with pytest.raises(Exception):  # SQLite will raise IntegrityError
                conn.execute(
                    text("""
                        INSERT INTO evaluations 
                        (evaluation_id, input_hash, user_id, decision, score, 
                         timestamp, input_attributes, rules_triggered, reasons, created_at)
                        VALUES 
                        ('test-id', 'test-hash', 'test-user', 'INVALID', 0.5,
                         '2024-01-01T00:00:00', '{}', '[]', '[]', '2024-01-01T00:00:00')
                    """)
                )
                conn.commit()
            
            # Try to insert invalid score (> 1.0)
            with pytest.raises(Exception):  # SQLite will raise IntegrityError
                conn.execute(
                    text("""
                        INSERT INTO evaluations 
                        (evaluation_id, input_hash, user_id, decision, score, 
                         timestamp, input_attributes, rules_triggered, reasons, created_at)
                        VALUES 
                        ('test-id-2', 'test-hash-2', 'test-user', 'APPROVE', 1.5,
                         '2024-01-01T00:00:00', '{}', '[]', '[]', '2024-01-01T00:00:00')
                    """)
                )
                conn.commit()
    
    def test_init_database_idempotent(self, temp_db_url):
        """Test that calling init_database multiple times is safe."""
        # Initialize database twice
        init_database(temp_db_url)
        init_database(temp_db_url)  # Should not raise error
        
        # Verify tables still exist
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        assert "evaluations" in tables
    
    def test_init_database_with_echo(self, temp_db_url):
        """Test database initialization with SQL logging enabled."""
        # Should not raise error
        init_database(temp_db_url, echo=True)
        
        # Verify database was created
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        assert "evaluations" in tables


class TestDropAllTables:
    """Test dropping all tables from database."""
    
    def test_drop_all_tables(self, temp_db_url):
        """Test that drop_all_tables removes all tables."""
        # Initialize database
        init_database(temp_db_url)
        
        # Verify tables exist
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        tables_before = inspector.get_table_names()
        assert len(tables_before) > 0
        
        # Drop all tables
        drop_all_tables(temp_db_url)
        
        # Verify tables are gone
        inspector = inspect(engine)
        tables_after = inspector.get_table_names()
        assert len(tables_after) == 0
    
    def test_drop_all_tables_when_empty(self, temp_db_url):
        """Test dropping tables when database is already empty."""
        # Create empty database
        engine = create_engine(temp_db_url)
        
        # Drop tables (should not raise error)
        drop_all_tables(temp_db_url)
        
        # Verify no tables exist
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        assert len(tables) == 0


class TestGetEngine:
    """Test engine creation with connection pooling."""
    
    def test_get_engine_creates_engine(self, temp_db_url):
        """
        Test that get_engine creates a valid engine.
        
        Requirements: 7.5 (connection pooling)
        """
        engine = get_engine(temp_db_url)
        
        assert engine is not None
        assert engine.url.database is not None
    
    def test_get_engine_with_connection_pool(self, temp_db_url):
        """
        Test that get_engine sets up connection pooling.
        
        Requirements: 7.5
        """
        engine = get_engine(temp_db_url)
        
        # Verify pool settings
        assert engine.pool is not None
        assert engine.pool.size() >= 0  # Pool exists
    
    def test_get_engine_with_echo(self, temp_db_url):
        """Test engine creation with SQL logging enabled."""
        engine = get_engine(temp_db_url, echo=True)
        
        assert engine is not None
        assert engine.echo is True


class TestGetSessionFactory:
    """Test session factory creation."""
    
    def test_get_session_factory_creates_factory(self, temp_db_url):
        """Test that get_session_factory creates a valid session factory."""
        # Initialize database first
        init_database(temp_db_url)
        
        # Create session factory
        session_factory = get_session_factory(temp_db_url)
        
        assert session_factory is not None
        
        # Test creating a session
        session = session_factory()
        assert session is not None
        session.close()
    
    def test_session_factory_creates_working_sessions(self, temp_db_url):
        """Test that sessions from factory can execute queries."""
        # Initialize database
        init_database(temp_db_url)
        
        # Create session factory
        session_factory = get_session_factory(temp_db_url)
        
        # Create session and execute query
        session = session_factory()
        try:
            result = session.execute(text("SELECT 1"))
            assert result is not None
        finally:
            session.close()


class TestDatabaseSchema:
    """Test database schema details."""
    
    def test_evaluations_table_columns(self, temp_db_url):
        """Test that evaluations table has all required columns."""
        # Initialize database
        init_database(temp_db_url)
        
        # Inspect columns
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        columns = inspector.get_columns("evaluations")
        column_names = [col["name"] for col in columns]
        
        # Verify all required columns exist
        required_columns = [
            "evaluation_id",
            "input_hash",
            "user_id",
            "decision",
            "score",
            "timestamp",
            "input_attributes",
            "rules_triggered",
            "reasons",
            "created_at"
        ]
        
        for col in required_columns:
            assert col in column_names, f"Missing column: {col}"
    
    def test_evaluations_table_primary_key(self, temp_db_url):
        """Test that evaluations table has correct primary key."""
        # Initialize database
        init_database(temp_db_url)
        
        # Inspect primary key
        engine = create_engine(temp_db_url)
        inspector = inspect(engine)
        pk = inspector.get_pk_constraint("evaluations")
        
        assert "evaluation_id" in pk["constrained_columns"]
    
    def test_evaluations_table_unique_constraints(self, temp_db_url):
        """Test that evaluations table has unique constraint on input_hash."""
        # Initialize database
        init_database(temp_db_url)
        
        # Insert first record
        engine = create_engine(temp_db_url)
        with engine.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO evaluations 
                    (evaluation_id, input_hash, user_id, decision, score, 
                     timestamp, input_attributes, rules_triggered, reasons, created_at)
                    VALUES 
                    ('id-1', 'hash-1', 'user-1', 'APPROVE', 0.5,
                     '2024-01-01T00:00:00', '{}', '[]', '[]', '2024-01-01T00:00:00')
                """)
            )
            conn.commit()
            
            # Try to insert duplicate input_hash
            with pytest.raises(Exception):  # Should raise IntegrityError
                conn.execute(
                    text("""
                        INSERT INTO evaluations 
                        (evaluation_id, input_hash, user_id, decision, score, 
                         timestamp, input_attributes, rules_triggered, reasons, created_at)
                        VALUES 
                        ('id-2', 'hash-1', 'user-2', 'REJECT', 0.3,
                         '2024-01-01T00:00:00', '{}', '[]', '[]', '2024-01-01T00:00:00')
                    """)
                )
                conn.commit()


class TestInMemoryDatabase:
    """Test in-memory database functionality."""
    
    def test_in_memory_database_initialization(self):
        """Test that in-memory database can be initialized."""
        database_url = "sqlite:///:memory:"
        
        # Create engine first (to maintain connection)
        engine = create_engine(database_url)
        
        # Initialize in-memory database using the same engine
        Base.metadata.create_all(bind=engine)
        
        # Verify tables were created
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        assert "evaluations" in tables
    
    def test_in_memory_database_is_temporary(self):
        """Test that in-memory database doesn't persist across connections."""
        database_url = "sqlite:///:memory:"
        
        # Create first engine and initialize
        engine1 = create_engine(database_url)
        Base.metadata.create_all(bind=engine1)
        
        with engine1.connect() as conn:
            conn.execute(
                text("""
                    INSERT INTO evaluations 
                    (evaluation_id, input_hash, user_id, decision, score, 
                     timestamp, input_attributes, rules_triggered, reasons, created_at)
                    VALUES 
                    ('test-id', 'test-hash', 'test-user', 'APPROVE', 0.5,
                     '2024-01-01T00:00:00', '{}', '[]', '[]', '2024-01-01T00:00:00')
                """)
            )
            conn.commit()
            
            # Verify data exists in same connection
            result = conn.execute(text("SELECT COUNT(*) FROM evaluations"))
            count = result.scalar()
            assert count == 1
        
        # Create new engine (new in-memory database)
        engine2 = create_engine(database_url)
        Base.metadata.create_all(bind=engine2)
        
        with engine2.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM evaluations"))
            count = result.scalar()
            # New connection to in-memory DB starts fresh
            assert count == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
