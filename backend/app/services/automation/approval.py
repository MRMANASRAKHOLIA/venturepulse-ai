"""
Approval Service managing multi-step authorization gates for critical actions.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import ApprovalRequest, AuditLog


class ApprovalService:
    CRITICAL_ACTIONS = {
        "SEND_EXTERNAL_REPORT",
        "PUBLISH_CONTENT",
        "MODIFY_OFFICIAL_ASSUMPTions",
        "CONNECT_DATA_PROVIDER",
        "HIGH_COST_API_EXECUTION",
        "SYNC_THIRD_PARTY",
    }

    @staticmethod
    def requires_approval(action_type: str) -> bool:
        """Determines if the proposed action requires human confirmation."""
        return action_type in ApprovalService.CRITICAL_ACTIONS

    @staticmethod
    async def request_approval(
        session: AsyncSession,
        workspace_id: str,
        action_type: str,
        description: str,
        details: Dict[str, Any],
        requested_by: str = "AutomationEngine",
    ) -> ApprovalRequest:
        """Submits a request to the approval queue."""
        approval = ApprovalRequest(
            workspace_id=workspace_id,
            action_type=action_type,
            description=description,
            details=details,
            requested_by=requested_by,
            status="PENDING",
        )
        session.add(approval)
        await session.flush()
        return approval

    @staticmethod
    async def resolve_approval(
        session: AsyncSession,
        approval_id: str,
        status: str,  # APPROVED or REJECTED
        reviewed_by: str,
        comments: Optional[str] = None,
    ) -> Optional[ApprovalRequest]:
        """Approves or rejects an existing request and writes an audit record."""
        res = await session.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
        approval = res.scalars().first()
        if not approval or approval.status != "PENDING":
            return None

        approval.status = status
        approval.reviewed_by = reviewed_by
        approval.reviewer_comments = comments
        approval.reviewed_at = datetime.now(timezone.utc)

        # Audit log entry
        audit = AuditLog(
            workspace_id=approval.workspace_id,
            actor=reviewed_by,
            action=f"APPROVAL_{status}",
            entity_type="ApprovalRequest",
            entity_id=approval.id,
            payload={"action_type": approval.action_type, "comments": comments},
        )
        session.add(audit)
        await session.flush()
        return approval
