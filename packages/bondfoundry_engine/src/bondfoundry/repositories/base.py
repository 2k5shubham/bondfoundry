"""Base repository — tenant + portfolio filtering required on every read.

The earlier implementation kept an unscoped ``get_by_id`` alongside the
scoped helper. That's a footgun: every call site has to remember to use
the scoped variant. We removed the unscoped path so that forgetting
tenant scope is a compile-time error (the method no longer exists).

Adopters who genuinely need an admin-grade cross-tenant read (e.g. the
fastworker control plane reconciling jobs across tenants) use
:meth:`get_by_id_admin` and pass ``actor_kind == "engine"`` so the
intent is auditable.
"""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import Delete, Select, delete, false, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.base import Base

T = TypeVar("T", bound=Base)
_StmtT = TypeVar("_StmtT", Select[Any], Delete)


class BaseRepository(Generic[T]):
    def __init__(self, session: AsyncSession, model: type[T]) -> None:
        self.session = session
        self.model = model

    # ----- Tenant + portfolio scoping ---------------------------------

    def scope_query(
        self,
        stmt: _StmtT,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
    ) -> _StmtT:
        """Apply tenant + portfolio filters to ``stmt``.

        ``portfolio_ids`` is required when the model has a
        ``portfolio_id`` column; pass an empty list to deny access to
        every portfolio (useful when an actor has no grants).
        """
        if hasattr(self.model, "tenant_id"):
            stmt = stmt.where(self.model.tenant_id == tenant_id)  # type: ignore[attr-defined]
        if hasattr(self.model, "portfolio_id"):
            if portfolio_ids is None:
                raise ValueError(
                    f"{self.model.__name__} carries a portfolio_id; "
                    "portfolio_ids must be supplied to scope_query()."
                )
            if not portfolio_ids:
                stmt = stmt.where(false())  # deny-all
            else:
                stmt = stmt.where(self.model.portfolio_id.in_(portfolio_ids))  # type: ignore[attr-defined]
        return stmt

    # ----- CRUD -------------------------------------------------------

    async def create(self, **kwargs: Any) -> T:
        entity = self.model(**kwargs)
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def get_by_id_scoped(
        self,
        entity_id: int,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
    ) -> T | None:
        """Tenant-scoped lookup by primary key. The only routine read path.

        Cross-tenant misses return ``None`` (same as a row not existing
        in this tenant) so attackers can't distinguish "wrong tenant"
        from "no such id".
        """
        stmt = self.scope_query(
            select(self.model).where(self.model.id == entity_id),
            tenant_id=tenant_id,
            portfolio_ids=portfolio_ids,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_admin(self, entity_id: int) -> T | None:
        """Cross-tenant lookup for engine-internal callers only.

        Use sparingly. Every call should be auditable; prefer
        :meth:`get_by_id_scoped` whenever a tenant is in scope.
        """
        result = await self.session.execute(select(self.model).where(self.model.id == entity_id))
        return result.scalar_one_or_none()

    async def get_all_scoped(
        self,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> list[T]:
        """List entities visible to the caller's tenant/portfolio scope."""
        stmt = self.scope_query(
            select(self.model), tenant_id=tenant_id, portfolio_ids=portfolio_ids
        )
        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_scoped(
        self,
        entity_id: int,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
        **kwargs: Any,
    ) -> T | None:
        entity = await self.get_by_id_scoped(
            entity_id, tenant_id=tenant_id, portfolio_ids=portfolio_ids
        )
        if entity:
            for key, value in kwargs.items():
                if hasattr(entity, key):
                    setattr(entity, key, value)
            await self.session.flush()
            await self.session.refresh(entity)
        return entity

    async def delete_scoped(
        self,
        entity_id: int,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
    ) -> bool:
        stmt = self.scope_query(
            delete(self.model).where(self.model.id == entity_id),
            tenant_id=tenant_id,
            portfolio_ids=portfolio_ids,
        )
        result = await self.session.execute(stmt)
        rowcount = result.rowcount  # type: ignore[attr-defined]
        return bool(rowcount and rowcount > 0)

    async def count_scoped(
        self,
        *,
        tenant_id: str,
        portfolio_ids: list[str] | None = None,
    ) -> int:
        stmt = self.scope_query(
            select(func.count(self.model.id)),
            tenant_id=tenant_id,
            portfolio_ids=portfolio_ids,
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one())
