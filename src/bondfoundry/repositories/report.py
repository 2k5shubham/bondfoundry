"""Report repository."""

from datetime import date
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from sqlalchemy.orm import selectinload

from ..models import Report, ReportItem
from .base import BaseRepository


class ReportRepository(BaseRepository[Report]):
    """Repository for report operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Report)
    
    async def get_report_with_items(self, report_id: int) -> Optional[Report]:
        """Get report with all items loaded."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.items))
            .where(self.model.id == report_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_portfolio_and_date(
        self,
        portfolio_id: str,
        as_of: date,
        report_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Report]:
        """Get reports for a portfolio and date."""
        conditions = [
            self.model.portfolio_id == portfolio_id,
            self.model.as_of == as_of
        ]
        
        if report_type:
            conditions.append(self.model.type == report_type)
        
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.items))
            .where(and_(*conditions))
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_latest_report(
        self,
        portfolio_id: str,
        report_type: str,
        up_to_date: Optional[date] = None
    ) -> Optional[Report]:
        """Get latest report of a specific type for a portfolio."""
        conditions = [
            self.model.portfolio_id == portfolio_id,
            self.model.type == report_type,
            self.model.status == "completed"
        ]
        
        if up_to_date:
            conditions.append(self.model.as_of <= up_to_date)
        
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.items))
            .where(and_(*conditions))
            .order_by(desc(self.model.as_of), desc(self.model.created_at))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def get_reports_by_status(
        self,
        status: str,
        limit: int = 100
    ) -> List[Report]:
        """Get reports by status."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.status == status)
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def create_report_with_items(
        self,
        portfolio_id: str,
        as_of: date,
        report_type: str,
        items_data: List[dict],
        **kwargs
    ) -> Report:
        """Create report with items in a single transaction."""
        # Create report header
        report = await self.create(
            portfolio_id=portfolio_id,
            as_of=as_of,
            type=report_type,
            **kwargs
        )
        
        # Create items
        for item_data in items_data:
            item = ReportItem(
                report_id=report.id,
                **item_data
            )
            self.session.add(item)
        
        await self.session.flush()
        await self.session.refresh(report)
        
        # Load items
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.items))
            .where(self.model.id == report.id)
        )
        return result.scalar_one()


class ReportItemRepository(BaseRepository[ReportItem]):
    """Repository for report item operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, ReportItem)
    
    async def get_by_report_id(self, report_id: int) -> List[ReportItem]:
        """Get all items for a report."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.instrument))
            .where(self.model.report_id == report_id)
            .order_by(self.model.isin)
        )
        return list(result.scalars().all())
    
    async def get_by_isin(
        self,
        isin: str,
        limit: int = 10
    ) -> List[ReportItem]:
        """Get recent report items for an ISIN."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.report))
            .where(self.model.isin == isin)
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
