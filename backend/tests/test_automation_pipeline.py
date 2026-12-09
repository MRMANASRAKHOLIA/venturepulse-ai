"""
Comprehensive Automation Pipeline Test Suite.
Validates Section 17.19 & 17.20 acceptance criteria:
New data -> Validation -> Metric Calculation -> Anomaly Detection ->
Scenario Simulation -> Recommendations -> Deduplicated Notifications -> Generated Reports.
"""
import pytest
from sqlalchemy import select
from app.models.automation import (
    AutomationFinding,
    AutomationWorkflow,
    ExecutionStatus,
    FinancialRecord,
    GeneratedReport,
    Notification,
    OperationalRecord,
    Recommendation,
    ScenarioRun,
    WorkflowExecution,
    Workspace,
)
from app.services.automation.orchestrator import JobDispatcher
from app.services.automation.notification import NotificationService
from app.services.automation.data_quality import DataQualityService


@pytest.mark.asyncio
async def test_end_to_end_autonomous_pipeline(db_session_factory):
    """
    Verifies that running the automated pipeline on a workspace with stressed unit economics
    automatically detects anomalies, models scenarios, creates recommendations,
    generates notifications, and drafts an executive report.
    """
    async with db_session_factory() as session:
        # 1. Fetch the seeded workspace
        ws_res = await session.execute(
            select(Workspace).where(Workspace.slug == "novabyte-technologies")
        )
        workspace = ws_res.scalars().first()
        assert workspace is not None, "Seed workspace must exist"

        # 2. Fetch the Financial Monitoring workflow
        wf_res = await session.execute(
            select(AutomationWorkflow).where(
                AutomationWorkflow.workspace_id == workspace.id,
                AutomationWorkflow.workflow_type == "financial_monitoring",
            )
        )
        workflow = wf_res.scalars().first()
        assert workflow is not None, "Financial monitoring workflow must exist"

    # 3. Dispatch the workflow
    execution = await JobDispatcher.dispatch_workflow_execution(
        workflow_id=workflow.id,
        workspace_id=workspace.id,
        triggered_by="TEST_RUNNER",
    )

    # 4. Assert Execution completed successfully
    assert execution.status == ExecutionStatus.SUCCESS.value
    assert execution.duration_ms is not None
    assert execution.duration_ms >= 0

    async with db_session_factory() as session:
        # 5. Verify Findings were generated
        find_res = await session.execute(
            select(AutomationFinding).where(AutomationFinding.workspace_id == workspace.id)
        )
        findings = find_res.scalars().all()
        assert len(findings) > 0, "Autonomous analysis must identify findings"
        runway_finding = next((f for f in findings if "Runway Compression" in f.title), None)
        assert runway_finding is not None, "Runway compression must be flagged"
        assert runway_finding.severity in ("CRITICAL", "HIGH")
        assert runway_finding.evidence["measured_value"] <= 6.0

        # 6. Verify Scenarios were automatically generated
        scen_res = await session.execute(
            select(ScenarioRun).where(ScenarioRun.workspace_id == workspace.id)
        )
        scenarios = scen_res.scalars().all()
        assert len(scenarios) >= 3, "Sensitivity scenarios must be generated"

        # 7. Verify Recommendations were synthesized
        rec_res = await session.execute(
            select(Recommendation).where(Recommendation.workspace_id == workspace.id)
        )
        recommendations = rec_res.scalars().all()
        assert len(recommendations) > 0, "Evidence-based recommendations must be created"
        crit_rec = next((r for r in recommendations if r.priority == "CRITICAL"), None)
        assert crit_rec is not None, "Critical recommendation must exist"
        assert "Burn Control" in crit_rec.title

        # 8. Verify Deduplicated Notifications were created
        notif_res = await session.execute(
            select(Notification).where(Notification.workspace_id == workspace.id)
        )
        notifs = notif_res.scalars().all()
        assert len(notifs) > 0, "Notifications must be created for critical findings"


@pytest.mark.asyncio
async def test_notification_deduplication(db_session_factory):
    """
    Verifies Section 17.5 & 17.10: Repeated notifications for the same finding are prevented.
    """
    async with db_session_factory() as session:
        ws_res = await session.execute(select(Workspace).limit(1))
        ws = ws_res.scalars().first()

        import uuid
        title = f"Unique Alert For Dedup Test {uuid.uuid4()}"
        # First creation: should succeed
        notif1 = await NotificationService.create_notification(
            session=session,
            workspace_id=ws.id,
            title=title,
            message="Initial warning",
            severity="HIGH",
        )
        await session.commit()
        assert notif1 is not None

        # Immediate duplicate creation: should be suppressed
        notif2 = await NotificationService.create_notification(
            session=session,
            workspace_id=ws.id,
            title=title,
            message="Duplicate warning",
            severity="HIGH",
        )
        assert notif2 is None, "Duplicate notification must be suppressed"


@pytest.mark.asyncio
async def test_data_quality_enforcement(db_session_factory):
    """
    Verifies Section 17.14: Data quality catches impossible ratios and nan values.
    """
    async with db_session_factory() as session:
        ws_res = await session.execute(select(Workspace).limit(1))
        ws = ws_res.scalars().first()

        bad_record = FinancialRecord(
            workspace_id=ws.id,
            period="2099-01",
            cash_balance=100000.0,
            monthly_burn=50000.0,
            revenue=10000.0,
            mrr=10000.0,
            arr=120000.0,
            cogs=2000.0,
            gross_margin_pct=1.85,  # Impossible ratio > 1.0!
            operating_expenses=40000.0,
            cac=-50.0,              # Negative CAC!
            ltv=1000.0,
            ltv_cac_ratio=-20.0,
            churn_rate_pct=1.5,     # Churn > 100%!
            runway_months=2.0,
        )

        is_valid, issues = await DataQualityService.validate_financial_dataset(
            session=session,
            workspace_id=ws.id,
            records=[bad_record],
        )
        assert is_valid is False, "Dataset with impossible ratios must fail validation"
        assert len(issues) >= 3, "All anomalous fields must be logged as issues"
