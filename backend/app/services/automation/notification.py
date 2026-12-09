"""
Notification Service for in-app and email alert distribution.
Includes deduplication to prevent alert fatigue.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import Notification, NotificationPreference


class NotificationService:
    @staticmethod
    async def create_notification(
        session: AsyncSession,
        workspace_id: str,
        title: str,
        message: str,
        severity: str = "MEDIUM",  # CRITICAL, HIGH, MEDIUM, LOW, INFO
        source: str = "AUTOMATION",
        finding_id: Optional[str] = None,
        report_id: Optional[str] = None,
        dedup_window_hours: int = 24,
    ) -> Optional[Notification]:
        """
        Creates a notification if a duplicate title/finding hasn't been notified
        within the deduplication window.
        """
        # Deduplication check
        cutoff = datetime.now(timezone.utc) - timedelta(hours=dedup_window_hours)
        query = select(Notification).where(
            and_(
                Notification.workspace_id == workspace_id,
                Notification.title == title,
                Notification.created_at >= cutoff,
            )
        )
        if finding_id:
            query = select(Notification).where(
                and_(
                    Notification.workspace_id == workspace_id,
                    Notification.finding_id == finding_id,
                    Notification.created_at >= cutoff,
                )
            )

        res = await session.execute(query)
        existing = res.scalars().first()
        if existing:
            # Duplicate suppressed
            return None

        # Verify against workspace threshold preferences
        pref_query = select(NotificationPreference).where(
            NotificationPreference.workspace_id == workspace_id
        )
        pref_res = await session.execute(pref_query)
        pref = pref_res.scalars().first()

        severity_ranks = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
        min_rank = severity_ranks.get(pref.alert_threshold if pref else "MEDIUM", 2)
        current_rank = severity_ranks.get(severity, 2)

        if current_rank < min_rank:
            # Below user threshold
            return None

        notif = Notification(
            workspace_id=workspace_id,
            title=title,
            message=message,
            severity=severity,
            source=source,
            finding_id=finding_id,
            report_id=report_id,
            is_read=False,
        )
        session.add(notif)
        await session.flush()
        return notif
