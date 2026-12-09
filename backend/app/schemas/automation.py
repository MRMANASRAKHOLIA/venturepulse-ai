"""
Pydantic schemas for VenturePulse AI Automation Engine.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ── Workspaces ───────────────────────────────────────────────────────────────

class WorkspaceBase(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    currency: str = "USD"


class WorkspaceResponse(WorkspaceBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Workflow Schemas ─────────────────────────────────────────────────────────

class WorkflowConfig(BaseModel):
    runway_threshold_months: float = 6.0
    burn_increase_threshold_pct: float = 0.20
    gross_margin_decline_threshold_pct: float = 0.05
    churn_increase_threshold_pct: float = 0.02
    cac_increase_threshold_pct: float = 0.15
    resolution_time_spike_threshold_pct: float = 0.25
    relevance_threshold: float = 0.60
    materiality_strict: bool = True
    auto_run_scenarios: bool = True


class AutomationWorkflowCreate(BaseModel):
    name: str
    workflow_type: str
    description: Optional[str] = None
    cron_expression: str = "0 8 * * *"
    schedule_timezone: str = "Asia/Kolkata"
    monitored_workspaces: List[str] = []
    config: Dict[str, Any] = Field(default_factory=dict)
    is_enabled: bool = True


class AutomationWorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    cron_expression: Optional[str] = None
    schedule_timezone: Optional[str] = None
    monitored_workspaces: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None
    is_enabled: Optional[bool] = None
    is_paused: Optional[bool] = None


class AutomationWorkflowResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    workflow_type: str
    description: Optional[str]
    is_enabled: bool
    is_paused: bool
    cron_expression: str
    schedule_timezone: str
    monitored_workspaces: List[str]
    config: Dict[str, Any]
    last_run_at: Optional[datetime]
    next_run_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Execution Schemas ────────────────────────────────────────────────────────

class WorkflowExecutionResponse(BaseModel):
    id: str
    correlation_id: str
    workflow_id: str
    workspace_id: str
    status: str
    triggered_by: str
    input_data: Dict[str, Any]
    output_data: Dict[str, Any]
    error_details: Dict[str, Any]
    retry_count: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_ms: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Findings & Data Quality ──────────────────────────────────────────────────

class AutomationFindingResponse(BaseModel):
    id: str
    workflow_execution_id: Optional[str]
    workspace_id: str
    finding_type: str
    title: str
    summary: str
    severity: str
    evidence: Dict[str, Any]
    metrics_snapshot: Dict[str, Any]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class DataQualityIssueResponse(BaseModel):
    id: str
    workspace_id: str
    workflow_execution_id: Optional[str]
    dataset_type: str
    issue_type: str
    field_name: Optional[str]
    severity: str
    details: Dict[str, Any]
    is_resolved: bool
    resolved_at: Optional[datetime]
    resolution_note: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Recommendations & Outcomes ───────────────────────────────────────────────

class RecommendationActionRequest(BaseModel):
    status: str  # ACCEPTED, REJECTED, DEFERRED, IMPLEMENTED
    user_notes: Optional[str] = None


class RecommendationOutcomeCreate(BaseModel):
    recommendation_id: str
    observed_metrics: Dict[str, Any]
    actual_impact: str
    evaluation_notes: str


class RecommendationResponse(BaseModel):
    id: str
    finding_id: str
    workspace_id: str
    title: str
    finding_summary: str
    supporting_data: Dict[str, Any]
    news_sources: List[Any]
    business_implication: str
    proposed_intervention: str
    estimated_impact: str
    calculation_method: str
    confidence_level: str
    priority: str
    expected_timeframe: str
    suggested_success_metric: str
    status: str
    assumptions: List[Any]
    limitations: List[Any]
    user_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Approvals & Notifications ────────────────────────────────────────────────

class ApprovalActionRequest(BaseModel):
    status: str  # APPROVED, REJECTED
    comments: Optional[str] = None


class ApprovalRequestResponse(BaseModel):
    id: str
    workspace_id: str
    action_type: str
    description: str
    details: Dict[str, Any]
    requested_by: str
    status: str
    reviewed_by: Optional[str]
    reviewer_comments: Optional[str]
    requested_at: datetime
    reviewed_at: Optional[datetime]

    class Config:
        from_attributes = True


class NotificationResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    message: str
    severity: str
    source: str
    finding_id: Optional[str]
    report_id: Optional[str]
    is_read: bool
    read_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationPreferenceUpdate(BaseModel):
    channel: Optional[str] = None
    alert_threshold: Optional[str] = None
    email_recipient: Optional[str] = None
    daily_digest_enabled: Optional[bool] = None
    weekly_digest_enabled: Optional[bool] = None


# ── Scenario Runs & Reports ──────────────────────────────────────────────────

class ScenarioRunCreate(BaseModel):
    name: str
    description: Optional[str] = None
    baseline_assumptions: Dict[str, Any]
    changed_assumptions: Dict[str, Any]
    reporting_period: str


class ScenarioRunResponse(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: Optional[str]
    baseline_assumptions: Dict[str, Any]
    changed_assumptions: Dict[str, Any]
    reporting_period: str
    calculation_method: str
    cash_and_runway_impact: Dict[str, Any]
    revenue_and_burn_impact: Dict[str, Any]
    break_even_impact: Dict[str, Any]
    missing_inputs: List[Any]
    uncertainty_notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class GeneratedReportResponse(BaseModel):
    id: str
    workspace_id: str
    report_type: str
    title: str
    reporting_period: str
    content: Dict[str, Any]
    executive_summary: str
    data_freshness_status: str
    source_references: List[Any]
    limitations: List[Any]
    unresolved_questions: List[Any]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Automation Overview Stats (Section 17.1) ─────────────────────────────────

class AutomationOverviewStats(BaseModel):
    active_workflows_count: int
    successful_jobs_count: int
    failed_jobs_count: int
    pending_jobs_count: int
    last_successful_execution: Optional[datetime]
    next_scheduled_execution: Optional[datetime]
    findings_awaiting_review_count: int
    critical_data_quality_issues_count: int
    important_financial_alerts_count: int
    important_operational_alerts_count: int
    news_monitoring_status: str
    recent_reports_count: int
    estimated_api_usage_usd: float
    total_tokens_used: int
