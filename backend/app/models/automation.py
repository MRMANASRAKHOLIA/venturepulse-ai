"""
SQLAlchemy models for VenturePulse AI Autonomous Intelligence Engine.
Compliant with Section 17.16 and full workspace isolation.
"""
from __future__ import annotations

import enum
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.types import JSON

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    currency = Column(String(10), default="USD", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    workflows = relationship("AutomationWorkflow", back_populates="workspace", cascade="all, delete-orphan")
    financial_records = relationship("FinancialRecord", back_populates="workspace", cascade="all, delete-orphan")
    operational_records = relationship("OperationalRecord", back_populates="workspace", cascade="all, delete-orphan")


class WorkflowType(str, enum.Enum):
    FINANCIAL_MONITORING = "financial_monitoring"
    OPERATIONAL_BOTTLENECK = "operational_bottleneck"
    MARKET_NEWS_MONITORING = "market_news_monitoring"
    CROSS_MODULE_INVESTIGATOR = "cross_module_investigator"
    DAILY_HEALTH_CHECK = "daily_health_check"
    WEEKLY_INVESTMENT_REPORT = "weekly_investment_report"
    MONTHLY_FINANCIAL_REVIEW = "monthly_financial_review"


class ExecutionStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    PARTIAL = "PARTIAL"


class TriggerSource(str, enum.Enum):
    SCHEDULE = "SCHEDULE"
    EVENT = "EVENT"
    MANUAL = "MANUAL"


class AutomationWorkflow(Base):
    __tablename__ = "automation_workflows"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    workflow_type = Column(String(64), nullable=False, index=True)
    description = Column(Text, nullable=True)
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_paused = Column(Boolean, default=False, nullable=False)
    cron_expression = Column(String(64), default="0 8 * * *", nullable=False)
    schedule_timezone = Column(String(64), default="Asia/Kolkata", nullable=False)
    monitored_workspaces = Column(JSON, default=list, nullable=False)
    config = Column(JSON, default=dict, nullable=False)  # configurable thresholds
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="workflows")
    executions = relationship("WorkflowExecution", back_populates="workflow", cascade="all, delete-orphan")
    schedules = relationship("WorkflowSchedule", back_populates="workflow", cascade="all, delete-orphan")


class WorkflowSchedule(Base):
    __tablename__ = "workflow_schedules"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workflow_id = Column(String(36), ForeignKey("automation_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    schedule_type = Column(String(32), default="CRON", nullable=False)
    cron_expression = Column(String(64), nullable=False)
    timezone = Column(String(64), default="Asia/Kolkata", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    workflow = relationship("AutomationWorkflow", back_populates="schedules")


class WorkflowExecution(Base):
    __tablename__ = "workflow_executions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    correlation_id = Column(String(36), default=gen_uuid, nullable=False, index=True)
    workflow_id = Column(String(36), ForeignKey("automation_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), default=ExecutionStatus.PENDING.value, nullable=False, index=True)
    triggered_by = Column(String(32), default=TriggerSource.SCHEDULE.value, nullable=False)
    input_data = Column(JSON, default=dict, nullable=False)
    output_data = Column(JSON, default=dict, nullable=False)
    error_details = Column(JSON, default=dict, nullable=False)
    retry_count = Column(Integer, default=0, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    workflow = relationship("AutomationWorkflow", back_populates="executions")
    findings = relationship("AutomationFinding", back_populates="execution", cascade="all, delete-orphan")


class AutomationEvent(Base):
    __tablename__ = "automation_events"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    idempotency_key = Column(String(128), unique=True, nullable=False, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_ids = Column(JSON, default=dict, nullable=False)
    payload = Column(JSON, default=dict, nullable=False)
    source = Column(String(128), default="internal", nullable=False)
    status = Column(String(32), default="PENDING", nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AutomationFinding(Base):
    __tablename__ = "automation_findings"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workflow_execution_id = Column(String(36), ForeignKey("workflow_executions.id", ondelete="SET NULL"), nullable=True, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_type = Column(String(64), nullable=False, index=True)  # FINANCIAL, OPERATIONAL, MARKET, RISK, CROSS_MODULE
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    severity = Column(String(32), default="MEDIUM", nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    evidence = Column(JSON, default=dict, nullable=False)
    metrics_snapshot = Column(JSON, default=dict, nullable=False)
    status = Column(String(32), default="AWAITING_REVIEW", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    execution = relationship("WorkflowExecution", back_populates="findings")
    recommendations = relationship("Recommendation", back_populates="finding", cascade="all, delete-orphan")


class DataQualityIssue(Base):
    __tablename__ = "data_quality_issues"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_execution_id = Column(String(36), ForeignKey("workflow_executions.id", ondelete="SET NULL"), nullable=True)
    dataset_type = Column(String(64), nullable=False)  # financial, operational, news
    issue_type = Column(String(64), nullable=False, index=True)  # MISSING_FIELD, INVALID_NUMERIC, DUPLICATE_RECORD, DATE_GAP, etc.
    field_name = Column(String(128), nullable=True)
    severity = Column(String(32), default="MEDIUM", nullable=False)
    details = Column(JSON, default=dict, nullable=False)
    is_resolved = Column(Boolean, default=False, nullable=False, index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    finding_id = Column(String(36), ForeignKey("automation_findings.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    finding_summary = Column(Text, nullable=False)
    supporting_data = Column(JSON, default=dict, nullable=False)
    news_sources = Column(JSON, default=list, nullable=False)
    business_implication = Column(Text, nullable=False)
    proposed_intervention = Column(Text, nullable=False)
    estimated_impact = Column(Text, nullable=False)
    calculation_method = Column(Text, nullable=False)
    confidence_level = Column(String(32), default="MEDIUM", nullable=False)  # HIGH, MEDIUM, LOW, HYPOTHESIS
    priority = Column(String(32), default="MEDIUM", nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW
    expected_timeframe = Column(String(64), default="30 days", nullable=False)
    suggested_success_metric = Column(String(255), nullable=False)
    status = Column(String(32), default="PENDING", nullable=False, index=True)  # PENDING, ACCEPTED, REJECTED, DEFERRED, IMPLEMENTED
    assumptions = Column(JSON, default=list, nullable=False)
    limitations = Column(JSON, default=list, nullable=False)
    user_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    finding = relationship("AutomationFinding", back_populates="recommendations")
    outcomes = relationship("RecommendationOutcome", back_populates="recommendation", cascade="all, delete-orphan")


class RecommendationOutcome(Base):
    __tablename__ = "recommendation_outcomes"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    recommendation_id = Column(String(36), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True)
    baseline_metrics = Column(JSON, default=dict, nullable=False)
    predicted_outcome = Column(JSON, default=dict, nullable=False)
    observed_metrics = Column(JSON, default=dict, nullable=False)
    actual_impact = Column(Text, nullable=True)
    evaluation_notes = Column(Text, nullable=True)
    variance_analysis = Column(JSON, default=dict, nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    recommendation = relationship("Recommendation", back_populates="outcomes")


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(64), nullable=False)  # SEND_REPORT, MODIFY_ASSUMPTION, CONNECT_PROVIDER, HIGH_COST_API, EXTERNAL_SYNC
    description = Column(Text, nullable=False)
    details = Column(JSON, default=dict, nullable=False)
    requested_by = Column(String(128), default="AutomationEngine", nullable=False)
    status = Column(String(32), default="PENDING", nullable=False, index=True)  # PENDING, APPROVED, REJECTED
    reviewed_by = Column(String(128), nullable=True)
    reviewer_comments = Column(Text, nullable=True)
    requested_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(32), default="IN_APP", nullable=False)  # IN_APP, EMAIL
    alert_threshold = Column(String(32), default="MEDIUM", nullable=False)  # CRITICAL, HIGH, MEDIUM, LOW
    email_recipient = Column(String(255), nullable=True)
    daily_digest_enabled = Column(Boolean, default=False, nullable=False)
    weekly_digest_enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(32), default="MEDIUM", nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    source = Column(String(64), default="AUTOMATION", nullable=False)
    finding_id = Column(String(36), ForeignKey("automation_findings.id", ondelete="SET NULL"), nullable=True)
    report_id = Column(String(36), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_execution_id = Column(String(36), ForeignKey("workflow_executions.id", ondelete="SET NULL"), nullable=True)
    report_type = Column(String(64), nullable=False, index=True)  # DAILY_BRIEFING, WEEKLY_INTELLIGENCE, MONTHLY_FINANCIAL, ANOMALY_INVESTIGATION, OPERATIONAL_IMPROVEMENT, SCENARIO_COMPARISON
    title = Column(String(255), nullable=False)
    reporting_period = Column(String(64), nullable=False)
    content = Column(JSON, default=dict, nullable=False)
    executive_summary = Column(Text, nullable=False)
    data_freshness_status = Column(String(64), default="FRESH", nullable=False)
    source_references = Column(JSON, default=list, nullable=False)
    limitations = Column(JSON, default=list, nullable=False)
    unresolved_questions = Column(JSON, default=list, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ScenarioRun(Base):
    __tablename__ = "scenario_runs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_execution_id = Column(String(36), ForeignKey("workflow_executions.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    baseline_assumptions = Column(JSON, default=dict, nullable=False)
    changed_assumptions = Column(JSON, default=dict, nullable=False)
    reporting_period = Column(String(64), nullable=False)
    calculation_method = Column(String(128), default="Deterministic DCF & Burn Model", nullable=False)
    cash_and_runway_impact = Column(JSON, default=dict, nullable=False)
    revenue_and_burn_impact = Column(JSON, default=dict, nullable=False)
    break_even_impact = Column(JSON, default=dict, nullable=False)
    missing_inputs = Column(JSON, default=list, nullable=False)
    uncertainty_notes = Column(Text, nullable=True)
    is_official_assumption = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), nullable=False, index=True)
    actor = Column(String(128), nullable=False)
    action = Column(String(128), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(64), nullable=True)
    payload = Column(JSON, default=dict, nullable=False)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ProviderUsageRecord(Base):
    __tablename__ = "provider_usage_records"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    provider_name = Column(String(64), nullable=False, index=True)
    endpoint = Column(String(128), nullable=False)
    tokens_used = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)
    execution_id = Column(String(36), nullable=True)
    workspace_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


# ── Domain Data Entities for VenturePulse AI ─────────────────────────────────

class FinancialRecord(Base):
    __tablename__ = "financial_records"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    period = Column(String(32), nullable=False)  # e.g. "2026-Q1", "2026-09"
    cash_balance = Column(Float, nullable=False)
    monthly_burn = Column(Float, nullable=False)
    revenue = Column(Float, nullable=False)
    mrr = Column(Float, nullable=False)
    arr = Column(Float, nullable=False)
    cogs = Column(Float, nullable=False)
    gross_margin_pct = Column(Float, nullable=False)
    operating_expenses = Column(Float, nullable=False)
    cac = Column(Float, nullable=False)
    ltv = Column(Float, nullable=False)
    ltv_cac_ratio = Column(Float, nullable=False)
    churn_rate_pct = Column(Float, nullable=False)
    runway_months = Column(Float, nullable=False)
    raw_payload = Column(JSON, default=dict, nullable=False)
    is_validated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="financial_records")


class OperationalRecord(Base):
    __tablename__ = "operational_records"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    workspace_id = Column(String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True)
    period = Column(String(32), nullable=False)
    onboarding_completion_rate = Column(Float, nullable=False)
    median_resolution_time_hrs = Column(Float, nullable=False)
    support_backlog_count = Column(Integer, nullable=False)
    support_throughput = Column(Integer, nullable=False)
    funnel_dropoff_rate = Column(Float, nullable=False)
    cost_per_transaction = Column(Float, nullable=False)
    raw_payload = Column(JSON, default=dict, nullable=False)
    is_validated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    workspace = relationship("Workspace", back_populates="operational_records")


class NewsArticle(Base):
    __tablename__ = "news_articles"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    title = Column(String(512), nullable=False)
    url = Column(String(1024), unique=True, nullable=False, index=True)
    source = Column(String(255), nullable=False)
    summary = Column(Text, nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    entities = Column(JSON, default=list, nullable=False)
    sentiment_score = Column(Float, default=0.0, nullable=False)  # -1.0 to +1.0
    sentiment_label = Column(String(32), default="NEUTRAL", nullable=False)
    topic = Column(String(64), default="GENERAL", nullable=False)
    relevance_scores = Column(JSON, default=dict, nullable=False)  # workspace_id -> score
    is_material = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
