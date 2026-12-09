"""
Audit Log Service for tracking compliance, security, and administrative actions.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import AuditLog


class AuditLogService:
    @staticmethod
    async def log_action(
        session: AsyncSession,
        workspace_id: str,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
    ) -> AuditLog:
        """Create an immutable audit log entry."""
        entry = AuditLog(
            workspace_id=workspace_id,
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload or {},
            ip_address=ip_address,
        )
        session.add(entry)
        await session.flush()
        return entry
