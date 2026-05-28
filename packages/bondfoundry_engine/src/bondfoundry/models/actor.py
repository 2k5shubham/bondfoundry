"""Actor model — every audit row attributes to an actor.

Actor ids carry a kind prefix the SoD model depends on:

- ``human:*`` — a real person (typically ``human:oidc:<sub>``)
- ``llm:*``   — a Claude session (typically ``llm:sess-<ulid>``)
- ``engine:*`` — background jobs and scheduled tasks

Rows are auto-provisioned on first contact by the MCP auth layer; the
engine never refuses an unknown actor id with a valid kind prefix
because the LLM session id is opaque until the agent service mints it.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseNoTimestamps


class ActorKind(str, Enum):
    HUMAN = "human"
    LLM = "llm"
    ENGINE = "engine"


class Actor(BaseNoTimestamps):
    __tablename__ = "actors"

    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    kind: Mapped[ActorKind] = mapped_column(SQLEnum(ActorKind), nullable=False, index=True)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    tenant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("tenants.id"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    tenant = relationship("Tenant", lazy="select")
    portfolio_access = relationship(
        "ActorPortfolioAccess",
        back_populates="actor",
        cascade="all, delete-orphan",
        lazy="select",
    )

    def __repr__(self) -> str:
        return f"<Actor(id={self.id!r}, kind={self.kind.value}, tenant={self.tenant_id!r})>"
