"""
Database initialization and management utilities.

This module provides functions to initialize the database schema,
set up connection pooling, and manage database lifecycle.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
import logging

from .db_models import Base

logger = logging.getLogger(__name__)


def init_database(database_url: str, echo: bool = False) -> None:
    """
    Initialize the database by creating all tables with proper schema.
    
    This function:
    - Creates the database engine with connection pooling
    - Creates all tables defined in the SQLAlchemy models
    - Sets up indexes and constraints
    
    Args:
        database_url: SQLAlchemy database URL (e.g., "sqlite:///./evaluations.db")
        echo: If True, log all SQL statements (useful for debugging)
    
    Raises:
        Exception: If database initialization fails
    
    Requirements:
    - 7.5: Create tables with proper schema and set up connection pooling
    """
    try:
        logger.info(f"Initializing database: {database_url}")
        
        # Create engine with appropriate settings for database type
        if database_url.startswith("sqlite"):
            engine = create_engine(
                database_url,
                pool_pre_ping=True,
                echo=echo
            )
        else:
            # For PostgreSQL and other databases, use QueuePool with connection pooling
            engine = create_engine(
                database_url,
                poolclass=QueuePool,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                pool_recycle=3600,
                echo=echo
            )
        
        logger.info("Creating database tables...")
        
        # Create all tables defined in Base metadata
        # This will create:
        # - evaluations table with all columns
        # - Check constraints for decision and score
        # - Indexes on evaluation_id (primary key), input_hash, user_id, timestamp
        Base.metadata.create_all(bind=engine)
        
        logger.info("Database tables created successfully")
        
        # Verify table creation
        with engine.connect() as connection:
            # Check if evaluations table exists
            result = connection.execute(
                text("SELECT name FROM sqlite_master WHERE type='table' AND name='evaluations'")
            )
            tables = result.fetchall()
            
            if tables:
                logger.info("Verified: evaluations table exists")
            else:
                logger.warning("Warning: evaluations table not found after creation")
        
        logger.info("Database initialization complete")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def drop_all_tables(database_url: str) -> None:
    """
    Drop all tables from the database.
    
    WARNING: This will delete all data! Use only for testing or reset.
    
    Args:
        database_url: SQLAlchemy database URL
    
    Raises:
        Exception: If operation fails
    """
    try:
        logger.warning(f"Dropping all tables from database: {database_url}")
        
        engine = create_engine(database_url)
        Base.metadata.drop_all(bind=engine)
        
        logger.warning("All tables dropped successfully")
        
    except Exception as e:
        logger.error(f"Failed to drop tables: {e}")
        raise


def get_engine(database_url: str, echo: bool = False):
    """
    Create and return a database engine with connection pooling.
    
    Args:
        database_url: SQLAlchemy database URL
        echo: If True, log all SQL statements
    
    Returns:
        SQLAlchemy Engine instance
    
    Requirements:
    - 7.5: Set up connection pooling
    """
    # SQLite uses SingletonThreadPool by default, which doesn't support
    # pool_size/max_overflow parameters
    if database_url.startswith("sqlite"):
        return create_engine(
            database_url,
            pool_pre_ping=True,
            echo=echo
        )
    else:
        # For PostgreSQL and other databases, use QueuePool
        return create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=echo
        )


def get_session_factory(database_url: str):
    """
    Create and return a session factory for database operations.
    
    Args:
        database_url: SQLAlchemy database URL
    
    Returns:
        SQLAlchemy sessionmaker instance
    """
    engine = get_engine(database_url)
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


if __name__ == "__main__":
    """
    Command-line interface for database initialization.
    
    Usage:
        python -m decision_engine.database
    
    This will initialize the database using the default SQLite path.
    """
    import sys
    import os
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Get database URL from environment or use default
    database_url = os.getenv("DATABASE_URL", "sqlite:///./evaluations.db")
    
    print(f"Initializing database: {database_url}")
    print("This will create all required tables and indexes.")
    
    # Check if user wants to proceed
    if len(sys.argv) > 1 and sys.argv[1] == "--drop":
        response = input("WARNING: This will DROP all existing tables! Continue? (yes/no): ")
        if response.lower() == "yes":
            drop_all_tables(database_url)
            print("All tables dropped.")
        else:
            print("Operation cancelled.")
            sys.exit(0)
    
    # Initialize database
    try:
        init_database(database_url, echo=True)
        print("\nDatabase initialization complete!")
        print(f"Database location: {database_url}")
        print("\nCreated tables:")
        print("  - evaluations (with indexes on evaluation_id, input_hash, user_id, timestamp)")
    except Exception as e:
        print(f"\nError: Failed to initialize database: {e}")
        sys.exit(1)
