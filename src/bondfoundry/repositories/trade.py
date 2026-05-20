"""Trade repository."""

from datetime import date
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from sqlalchemy.orm import selectinload

from ..models import Trade
from .base import BaseRepository


class TradeRepository(BaseRepository[Trade]):
    """Repository for trade operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Trade)
    
    async def get_by_portfolio(
        self, 
        portfolio_id: str, 
        limit: int = 1000,
        offset: int = 0
    ) -> List[Trade]:
        """Get trades by portfolio."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(self.model.portfolio_id == portfolio_id)
            .order_by(desc(self.model.trade_date))
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_isin(
        self, 
        isin: str, 
        limit: int = 1000,
        offset: int = 0
    ) -> List[Trade]:
        """Get trades by ISIN."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(self.model.isin == isin)
            .order_by(desc(self.model.trade_date))
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_portfolio_and_isin(
        self,
        portfolio_id: str,
        isin: str,
        as_of_date: Optional[date] = None,
        limit: int = 1000
    ) -> List[Trade]:
        """Get trades for a specific portfolio and instrument."""
        query = select(self.model).options(selectinload(self.model.instrument))
        
        conditions = [
            self.model.portfolio_id == portfolio_id,
            self.model.isin == isin
        ]
        
        if as_of_date:
            conditions.append(self.model.trade_date <= as_of_date)
        
        result = await self.session.execute(
            query
            .where(and_(*conditions))
            .order_by(desc(self.model.trade_date))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_date_range(
        self,
        start_date: date,
        end_date: date,
        portfolio_id: Optional[str] = None,
        limit: int = 1000
    ) -> List[Trade]:
        """Get trades within a date range."""
        conditions = [
            self.model.trade_date >= start_date,
            self.model.trade_date <= end_date
        ]
        
        if portfolio_id:
            conditions.append(self.model.portfolio_id == portfolio_id)
        
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(and_(*conditions))
            .order_by(desc(self.model.trade_date))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_for_position_calculation(
        self,
        portfolio_id: str,
        isin: str,
        as_of_date: date
    ) -> List[Trade]:
        """Get all trades needed for position calculation."""
        result = await self.session.execute(
            select(self.model)
            .where(and_(
                self.model.portfolio_id == portfolio_id,
                self.model.isin == isin,
                self.model.trade_date <= as_of_date
            ))
            .order_by(self.model.trade_date)
        )
        return list(result.scalars().all())
