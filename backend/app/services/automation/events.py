"""
Event Detection and Ingestion Service.
Handles internal events with persistent storage, deduplication via idempotency keys,
and routing without circular loops.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import AutomationEvent


class EventType:
    FINANCIAL_DATA_IMPORTED = "FinancialDataImported"
    OPERATIONAL_DATA_IMPORTED = "OperationalDataImported"
    NEWS_ARTICLE_INGESTED = "NewsArticleIngested"
    FINANCIAL_THRESHOLD_BREACHED = "FinancialThresholdBreached"
    OPERATIONAL_ANOMALY_DETECTED = "OperationalAnomalyDetected"
    MATERIAL_MARKET_EVENT_DETECTED = "MaterialMarketEventDetected"
    SCENARIO_COMPLETED = "ScenarioCompleted"
    RECOMMENDATION_CREATED = "RecommendationCreated"
    APPROVAL_REQUESTED = "ApprovalRequested"
    REPORT_GENERATED = "ReportGenerated"
    AUTOMATION_FAILED = "AutomationFailed"


class EventDetectionService:
    @staticmethod
    async def publish_event(
        session: AsyncSession,
        event_type: str,
        workspace_id: str,
        idempotency_key: str,
        payload: Dict[str, Any],
        entity_ids: Optional[Dict[str, Any]] = None,
        source: str = "internal",
    ) -> Optional[AutomationEvent]:
        """
        Publishes an event idempotently.
        If an event with idempotency_key already exists, returns the existing event
        to avoid redundant triggering.
        """
        query = select(AutomationEvent).where(AutomationEvent.idempotency_key == idempotency_key)
        res = await session.execute(query)
        existing = res.scalars().first()
        if existing:
            return existing

        event = AutomationEvent(
            id=str(uuid.uuid4()),
            idempotency_key=idempotency_key,
            event_type=event_type,
            workspace_id=workspace_id,
            entity_ids=entity_ids or {},
            payload=payload,
            source=source,
            status="PENDING",
        )
        session.add(event)
        await session.flush()
        return event

    @staticmethod
    async def mark_event_processed(
        session: AsyncSession,
        event_id: str,
        status: str = "PROCESSED",
        error_message: Optional[str] = None,
    ) -> None:
        """Marks event status to prevent re-processing."""
        res = await session.execute(select(AutomationEvent).where(AutomationEvent.id == event_id))
        event = res.scalars().first()
        if event:
            event.status = status
            event.error_message = error_message
            event.processed_at = datetime.now(timezone.utc)
            await session.flush()
