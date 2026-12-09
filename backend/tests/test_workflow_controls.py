"""
Workflow Controls, Approvals, Scenarios, and Safety Tests.
Validates Section 17.1, 17.7, 17.8, 17.12, 17.15.
"""
import pytest
from sqlalchemy import select
from app.models.automation import (
    ApprovalRequest,
    AutomationWorkflow,
    ExecutionStatus,
    FinancialRecord,
    WorkflowExecution,
    Workspace,
)
from app.services.agents.analyst_agents import FinancialAnalystAgent, RestrictedToolRegistry
from app.services.analysis.scenario import ScenarioSimulationService
from app.services.automation.approval import ApprovalService
from app.services.automation.orchestrator import JobDispatcher


@pytest.mark.asyncio
async def test_workflow_pause_and_disable_behavior(db_session_factory):
    """
    Section 17.1: Never display or execute a workflow as active unless it is enabled.
    Disabled or paused workflows must cancel/skip execution safely.
    """
    async with db_session_factory() as session:
        ws_res = await session.execute(select(Workspace).limit(1))
        ws = ws_res.scalars().first()

        wf = AutomationWorkflow(
            workspace_id=ws.id,
            name="Paused Test Workflow",
            workflow_type="financial_monitoring",
            is_enabled=True,
            is_paused=True,  # PAUSED!
        )
        session.add(wf)
        await session.commit()
        await session.refresh(wf)
        wf_id = wf.id

    exec_record = await JobDispatcher.dispatch_workflow_execution(
        workflow_id=wf_id,
        workspace_id=ws.id,
        triggered_by="TEST_TRIGGER",
    )
    assert exec_record.status == ExecutionStatus.CANCELLED.value
    assert "disabled or paused" in exec_record.output_data.get("message", "")


@pytest.mark.asyncio
async def test_approval_gate_enforcement(db_session_factory):
    """
    Section 17.12: High consequence operations require explicit human approval.
    """
    assert ApprovalService.requires_approval("MODIFY_OFFICIAL_ASSUMPTions") is True
    assert ApprovalService.requires_approval("SEND_EXTERNAL_REPORT") is True
    assert ApprovalService.requires_approval("RUN_HYPOTHETICAL_SCENARIO") is False

    async with db_session_factory() as session:
        ws_res = await session.execute(select(Workspace).limit(1))
        ws = ws_res.scalars().first()

        req = await ApprovalService.request_approval(
            session=session,
            workspace_id=ws.id,
            action_type="SEND_EXTERNAL_REPORT",
            description="Email Q3 Financial memo to prospective LP group",
            details={"recipients": ["investor@fund.vc"]},
        )
        await session.commit()
        assert req.status == "PENDING"

        # Resolve approval
        resolved = await ApprovalService.resolve_approval(
            session=session,
            approval_id=req.id,
            status="APPROVED",
            reviewed_by="Partner User",
            comments="Approved after LP confidentiality review.",
        )
        await session.commit()
        assert resolved.status == "APPROVED"
        assert resolved.reviewed_by == "Partner User"


@pytest.mark.asyncio
async def test_restricted_tool_registry():
    """
    Section 17.7: Restricted tool registry deterministic calculations.
    """
    runway = RestrictedToolRegistry.calculate_runway(1200000.0, 200000.0)
    assert runway["runway_months"] == 6.0

    ltv_cac = RestrictedToolRegistry.calculate_ltv_cac(6000.0, 1500.0)
    assert ltv_cac["ltv_cac_ratio"] == 4.0

    sim = RestrictedToolRegistry.simulate_burn_scenario(1000000.0, 200000.0, 0.20)
    assert sim["revised_monthly_burn"] == 160000.0
    assert sim["revised_runway_months"] == 6.25


@pytest.mark.asyncio
async def test_ai_agent_offline_fallback(db_session_factory):
    """
    Section 17.7: When external AI provider is unavailable,
    deterministic fallbacks continue without interruption.
    """
    agent = FinancialAnalystAgent()
    async with db_session_factory() as session:
        ws_res = await session.execute(select(Workspace).limit(1))
        ws = ws_res.scalars().first()

        result = await agent.explain_unit_economics(session=session, workspace_id=ws.id)
        assert result["role"] == "Financial Analyst Agent"
        assert "Financial Unit Economics Analysis" in result["analysis"]
        assert "Runway" in result["analysis"]
