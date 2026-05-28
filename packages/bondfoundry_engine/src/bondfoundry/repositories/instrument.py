"""Instrument repository.

Instruments (bond reference data) are tenant-shared — every tenant sees
every ISIN — but every read still passes a ``tenant_id`` so callers
can't bypass the multi-tenant code path by accident. The MCP layer
logs the lookup against the caller's tenant for audit, even though the
row itself is universal.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Instrument
from .base import BaseRepository


class InstrumentRepository(BaseRepository[Instrument]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Instrument)

    async def get_by_isin(self, isin: str, *, tenant_id: str) -> Instrument | None:
        """Look up an instrument by ISIN.

        ``tenant_id`` is required (no default) so the type checker
        prevents accidental cross-tenant reads in tools that haven't
        plumbed identity through. The Instrument table itself is
        tenant-shared; the parameter exists to force callers to be
        explicit about whose context they're operating in.
        """
        _ = tenant_id  # parameter is reserved for future per-tenant catalogs
        result = await self.session.execute(
            select(self.model).where(self.model.isin == isin)
        )
        return result.scalar_one_or_none()

    async def get_by_issuer(
        self, issuer: str, *, tenant_id: str, limit: int = 100
    ) -> list[Instrument]:
        _ = tenant_id
        result = await self.session.execute(
            select(self.model)
            .where(self.model.issuer.ilike(f"%{issuer}%"))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_currency(
        self, currency: str, *, tenant_id: str, limit: int = 100
    ) -> list[Instrument]:
        _ = tenant_id
        result = await self.session.execute(
            select(self.model)
            .where(self.model.currency == currency)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_or_update_by_isin(
        self, *, tenant_id: str, **kwargs: Any
    ) -> Instrument:
        isin = kwargs.get("isin")
        if not isin:
            raise ValueError("ISIN is required")
        existing = await self.get_by_isin(isin, tenant_id=tenant_id)
        if existing:
            for key, value in kwargs.items():
                if hasattr(existing, key) and key != "isin":
                    setattr(existing, key, value)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing
        return await self.create(**kwargs)

    async def search(
        self, query: str, *, tenant_id: str, limit: int = 50
    ) -> list[Instrument]:
        _ = tenant_id
        result = await self.session.execute(
            select(self.model)
            .where(
                self.model.isin.ilike(f"%{query}%")
                | self.model.issuer.ilike(f"%{query}%")
            )
            .limit(limit)
        )
        return list(result.scalars().all())

    async def list_all(
        self, *, tenant_id: str, limit: int = 200, offset: int = 0
    ) -> list[Instrument]:
        _ = tenant_id
        result = await self.session.execute(
            select(self.model).offset(offset).limit(limit)
        )
        return list(result.scalars().all())
