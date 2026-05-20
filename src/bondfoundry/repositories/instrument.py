"""Instrument repository."""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..models import Instrument
from .base import BaseRepository


class InstrumentRepository(BaseRepository[Instrument]):
    """Repository for instrument operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Instrument)
    
    async def get_by_isin(self, isin: str) -> Optional[Instrument]:
        """Get instrument by ISIN."""
        result = await self.session.execute(
            select(self.model).where(self.model.isin == isin)
        )
        return result.scalar_one_or_none()
    
    async def get_by_issuer(self, issuer: str, limit: int = 100) -> List[Instrument]:
        """Get instruments by issuer."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.issuer.ilike(f"%{issuer}%"))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_currency(self, currency: str, limit: int = 100) -> List[Instrument]:
        """Get instruments by currency."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.currency == currency)
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def create_or_update_by_isin(self, **kwargs) -> Instrument:
        """Create new instrument or update existing by ISIN."""
        isin = kwargs.get("isin")
        if not isin:
            raise ValueError("ISIN is required")
        
        existing = await self.get_by_isin(isin)
        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key) and key != "isin":
                    setattr(existing, key, value)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing
        else:
            return await self.create(**kwargs)
    
    async def search(
        self, 
        query: str, 
        limit: int = 50
    ) -> List[Instrument]:
        """Search instruments by ISIN or issuer."""
        result = await self.session.execute(
            select(self.model)
            .where(
                self.model.isin.ilike(f"%{query}%") |
                self.model.issuer.ilike(f"%{query}%")
            )
            .limit(limit)
        )
        return list(result.scalars().all())
