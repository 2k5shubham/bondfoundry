"""Job repository."""

from datetime import datetime, timedelta
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, asc

from ..models import Job
from .base import BaseRepository


class JobRepository(BaseRepository[Job]):
    """Repository for job operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Job)
    
    async def get_by_status(
        self, 
        status: str, 
        limit: int = 100
    ) -> List[Job]:
        """Get jobs by status."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.status == status)
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_by_type(
        self, 
        job_type: str, 
        limit: int = 100
    ) -> List[Job]:
        """Get jobs by type."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.type == job_type)
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_pending_jobs(
        self, 
        job_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Job]:
        """Get pending jobs ordered by creation time."""
        conditions = [self.model.status == "pending"]
        
        if job_type:
            conditions.append(self.model.type == job_type)
        
        result = await self.session.execute(
            select(self.model)
            .where(and_(*conditions))
            .order_by(asc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_running_jobs(
        self,
        worker_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Job]:
        """Get currently running jobs."""
        conditions = [self.model.status == "running"]
        
        if worker_id:
            conditions.append(self.model.worker_id == worker_id)
        
        result = await self.session.execute(
            select(self.model)
            .where(and_(*conditions))
            .order_by(desc(self.model.started_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def get_recent_jobs(
        self,
        hours: int = 24,
        limit: int = 100
    ) -> List[Job]:
        """Get jobs from the last N hours."""
        since = datetime.utcnow() - timedelta(hours=hours)
        
        result = await self.session.execute(
            select(self.model)
            .where(self.model.created_at >= since)
            .order_by(desc(self.model.created_at))
            .limit(limit)
        )
        return list(result.scalars().all())
    
    async def mark_as_running(
        self,
        job_id: int,
        worker_id: str
    ) -> Optional[Job]:
        """Mark job as running with worker ID."""
        job = await self.get_by_id(job_id)
        if job and job.status == "pending":
            job.status = "running"
            job.worker_id = worker_id
            job.started_at = datetime.utcnow()
            await self.session.flush()
            await self.session.refresh(job)
        return job
    
    async def mark_as_completed(
        self,
        job_id: int,
        result: Optional[dict] = None
    ) -> Optional[Job]:
        """Mark job as completed with optional result."""
        job = await self.get_by_id(job_id)
        if job and job.status == "running":
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            if result:
                job.result = result
            await self.session.flush()
            await self.session.refresh(job)
        return job
    
    async def mark_as_failed(
        self,
        job_id: int,
        error_message: str
    ) -> Optional[Job]:
        """Mark job as failed with error message."""
        job = await self.get_by_id(job_id)
        if job:
            job.status = "failed"
            job.error_message = error_message
            job.completed_at = datetime.utcnow()
            job.retry_count = job.retry_count + 1
            await self.session.flush()
            await self.session.refresh(job)
        return job
    
    async def cleanup_old_jobs(
        self,
        older_than_days: int = 30,
        keep_failed: bool = True
    ) -> int:
        """Clean up old completed jobs."""
        from sqlalchemy import delete
        
        cutoff_date = datetime.utcnow() - timedelta(days=older_than_days)
        
        conditions = [
            self.model.completed_at < cutoff_date,
            self.model.status.in_(["completed"])
        ]
        
        if not keep_failed:
            conditions[-1] = self.model.status.in_(["completed", "failed"])
        
        result = await self.session.execute(
            delete(self.model).where(and_(*conditions))
        )
        return result.rowcount
