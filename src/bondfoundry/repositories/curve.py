"""Curve repository."""

from datetime import date
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..models import Curve, CurvePoint
from .base import BaseRepository

if TYPE_CHECKING:
    from ..models.curve import CurveSource, CurveType


class CurveRepository(BaseRepository[Curve]):
    """Repository for curve operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Curve)
    
    async def get_curve_with_points(
        self,
        curve_date: date,
        currency: str,
        curve_type: str = "PAR",
        source: str = "ecb"
    ) -> Optional[Curve]:
        """Get curve with all points loaded."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(and_(
                self.model.date == curve_date,
                self.model.currency == currency,
                self.model.type == curve_type,
                self.model.source == source
            ))
        )
        return result.scalar_one_or_none()
    
    async def get_latest_curve(
        self,
        currency: str,
        curve_type: str = "PAR",
        source: str = "ecb",
        up_to_date: Optional[date] = None
    ) -> Optional[Curve]:
        """Get the latest available curve for currency."""
        conditions = [
            self.model.currency == currency,
            self.model.type == curve_type,
            self.model.source == source
        ]
        
        if up_to_date:
            conditions.append(self.model.date <= up_to_date)
        
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(and_(*conditions))
            .order_by(desc(self.model.date))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def get_curves_by_date_range(
        self,
        start_date: date,
        end_date: date,
        currency: Optional[str] = None,
        curve_type: str = "PAR",
        source: str = "ecb"
    ) -> List[Curve]:
        """Get curves within a date range."""
        conditions = [
            self.model.date >= start_date,
            self.model.date <= end_date,
            self.model.type == curve_type,
            self.model.source == source
        ]
        
        if currency:
            conditions.append(self.model.currency == currency)
        
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(and_(*conditions))
            .order_by(self.model.date, self.model.currency)
        )
        return list(result.scalars().all())
    
    async def create_curve_with_points(
        self,
        curve_date: date,
        currency: str,
        curve_type: str,
        source: str,
        points_data: List[dict]
    ) -> Curve:
        """Create curve with points in a single transaction."""
        # Create curve header
        curve = await self.create(
            date=curve_date,
            currency=currency,
            type=curve_type,
            source=source
        )
        
        # Create points
        for point_data in points_data:
            point = CurvePoint(
                curve_id=curve.id,
                **point_data
            )
            self.session.add(point)
        
        await self.session.flush()
        await self.session.refresh(curve)
        
        # Load points
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(self.model.id == curve.id)
        )
        return result.scalar_one()
    
    async def delete_curve_with_points(self, curve_id: int) -> bool:
        """Delete curve and all its points."""
        # Points will be deleted automatically due to cascade
        return await self.delete(curve_id)
    
    async def get_available_dates(
        self,
        currency: str,
        curve_type: str = "PAR",
        source: str = "ecb",
        limit: int = 100
    ) -> List[date]:
        """Get available curve dates for a currency."""
        result = await self.session.execute(
            select(self.model.date)
            .where(and_(
                self.model.currency == currency,
                self.model.type == curve_type,
                self.model.source == source
            ))
            .order_by(desc(self.model.date))
            .limit(limit)
        )
        return [row[0] for row in result.all()]

    async def get_by_currency(
        self,
        currency: str,
        limit: int = 100,
    ) -> List[Curve]:
        """Get curves by currency."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(self.model.currency == currency)
            .order_by(desc(self.model.date))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_date_range(
        self,
        start_date: date,
        end_date: date,
        limit: int = 100,
    ) -> List[Curve]:
        """Get curves within date range."""
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(and_(
                self.model.date >= start_date,
                self.model.date <= end_date
            ))
            .order_by(desc(self.model.date))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_date_currency_source(
        self,
        curve_date: date,
        currency: str,
        source: "CurveSource",
    ) -> Optional[Curve]:
        """Get curve by date, currency, and source."""
        from ..models.curve import CurveSource as CS
        result = await self.session.execute(
            select(self.model)
            .options(selectinload(self.model.points))
            .where(and_(
                self.model.date == curve_date,
                self.model.currency == currency,
                self.model.source == source
            ))
        )
        return result.scalar_one_or_none()

    async def create_with_points(
        self,
        date: date,
        currency: str,
        type: "CurveType",
        source: "CurveSource",
        points: List[dict],
    ) -> Curve:
        """Create curve with points - alias for create_curve_with_points."""
        return await self.create_curve_with_points(
            curve_date=date,
            currency=currency,
            curve_type=type,
            source=source,
            points_data=points,
        )


class CurvePointRepository(BaseRepository[CurvePoint]):
    """Repository for curve point operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, CurvePoint)
    
    async def get_by_curve_id(self, curve_id: int) -> List[CurvePoint]:
        """Get all points for a curve."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.curve_id == curve_id)
            .order_by(self.model.term)
        )
        return list(result.scalars().all())
