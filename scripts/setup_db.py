#!/usr/bin/env python3
"""Database setup script."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from bondfoundry.config import get_settings
from bondfoundry.models.base import Base


async def create_database() -> None:
    """Create the database if it doesn't exist."""
    settings = get_settings()
    
    # Parse database URL to get connection details
    db_url = settings.database_url
    if "postgresql" in db_url:
        # Connect to postgres database to create our target database
        admin_url = db_url.replace("/bondfoundry", "/postgres")
        
        try:
            engine = create_async_engine(admin_url.replace("postgresql://", "postgresql+asyncpg://"))
            async with engine.begin() as conn:
                # Check if database exists
                result = await conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = 'bondfoundry'")
                )
                
                if not result.fetchone():
                    print("Creating database 'bondfoundry'...")
                    await conn.execute(text("COMMIT"))  # End transaction
                    await conn.execute(text("CREATE DATABASE bondfoundry"))
                    print("Database created successfully!")
                else:
                    print("Database 'bondfoundry' already exists.")
            
            await engine.dispose()
        except Exception as e:
            print(f"Error creating database: {e}")
            print("Please ensure PostgreSQL is running and accessible.")
            return


async def create_tables() -> None:
    """Create all tables."""
    settings = get_settings()
    
    try:
        engine = create_async_engine(settings.database_url.replace("postgresql://", "postgresql+asyncpg://"))
        
        async with engine.begin() as conn:
            print("Creating tables...")
            await conn.run_sync(Base.metadata.create_all)
            print("Tables created successfully!")
        
        await engine.dispose()
    except Exception as e:
        print(f"Error creating tables: {e}")


async def main() -> None:
    """Main setup function."""
    print("Setting up BondFoundry database...")
    
    await create_database()
    await create_tables()
    
    print("Database setup complete!")
    print("You can now run migrations with: uv run alembic upgrade head")


if __name__ == "__main__":
    asyncio.run(main())
