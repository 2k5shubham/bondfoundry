"""Position repository."""

from datetime import date
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from sqlalchemy.orm import selectinload

from ..models import Position
from .base import BaseRepository


class PositionRepository(BaseRepository[Position]):
    """Repository for position operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Position)
    
    async def get_by_portfolio_and_date(
        self, 
        portfolio_id: str, 
        as_of: date,
        limit: int = 1000
    ) -> List[Position]:
        """Get all positions for a portfolio on a specific date."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.as_of == as_of
            ))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_portfolio_isin_date(
        self,
        portfolio_id: str,
        isin: str,
        as_of: date
    ) -> Optional[Position]:
        """Get specific position by portfolio, ISIN, and date."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.isin == isin,
                self.model.as_of == as_of
            ))
        )
        return result.scalar_one_or_none()
    
    async def get_active_positions(
        self,
        portfolio_id: str,
        as_of: date,
        min_quantity: float = 0.01
    ) -> List[Position]:
        """Get positions with non-zero quantities above minimum threshold."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.as_of == as_of,
                abs(self.model.quantity) >= min_quantity
            ))
        )
        return list(result.scalars().all())
    
    async def get_latest_positions(
        self,
        portfolio_id: str,
        up_to_date: Optional[date] = None
    ) -> List[Position]:
        """Get latest positions for each ISIN in a portfolio."""
        # This is a simplified version - in production would use window functions
        if up_to_date is None:
            up_to_date = date.today()
        
        # Get latest as_of date first
        latest_date_result = await self.session.execute(
            select(self.model.as_of)
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.as_of <= up_to_date
            ))
            .order_by(desc(self.model.as_of))
            .limit(1)
        )
        latest_date = latest_date_result.scalar_one_or_none()
        
        if not latest_date:
            return []
        
        return await self.get_by_portfolio_and_date(portfolio_id, latest_date)
    
    async def upsert_position(
        self,
        portfolio_id: str,
        isin: str,
        as_of: date,
        **kwargs
    ) -> Position:
        """Create or update position."""
        existing = await self.get_by_portfolio_isin_date(portfolio_id, isin, as_of)
        
        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing
        else:
            return await self.create(
                portfolio_id=portfolio_id,
                isin=isin,
                as_of=as_of,
                **kwargs
            )
    
    async def get_position_history(
        self,
        portfolio_id: str,
        isin: str,
        start_date: date,
        end_date: date
    ) -> List[Position]:
        """Get position history for a specific instrument."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.isin == isin,
                self.model.as_of >= start_date,
                self.model.as_of <= end_date
            ))
            .order_by(self.model.as_of)
        )
        return list(result.scalars().all())
