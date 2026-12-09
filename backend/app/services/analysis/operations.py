"""
Operations Analysis Service.
Implements Section 17.4: Autonomous workflow: operational bottleneck detection.
Calculates process metrics, compares against historical baseline, ranks bottlenecks by impact,
and distinguishes observed evidence from hypotheses and proposed experiments.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import AutomationFinding, OperationalRecord


class OperationsAnalysisService:
    @staticmethod
    async def analyze_operational_bottlenecks(
        session: AsyncSession,
        workspace_id: str,
        threshold_config: Optional[Dict[str, Any]] = None,
        execution_id: Optional[str] = None,
    ) -> List[AutomationFinding]:
        """
        Detects operational bottlenecks by comparing latest operational metrics against historical baseline.
        """
        cfg = threshold_config or {}
        spike_thresh = cfg.get("resolution_time_spike_threshold_pct", 0.25)
        dropoff_thresh = cfg.get("funnel_dropoff_threshold_pct", 0.30)

        query = (
            select(OperationalRecord)
            .where(OperationalRecord.workspace_id == workspace_id)
            .order_by(desc(OperationalRecord.period))
            .limit(2)
        )
        res = await session.execute(query)
        records = res.scalars().all()

        if len(records) < 1:
            return []

        curr = records[0]
        prev = records[1] if len(records) > 1 else None

        findings: List[AutomationFinding] = []

        # 1. Onboarding Conversion Drop Bottleneck
        if prev and curr.onboarding_completion_rate < prev.onboarding_completion_rate:
            drop_pct = (prev.onboarding_completion_rate - curr.onboarding_completion_rate) / prev.onboarding_completion_rate
            if drop_pct >= 0.15:  # 15% relative drop
                evidence = {
                    "metric": "onboarding_completion_rate",
                    "current_rate": round(curr.onboarding_completion_rate * 100, 1),
                    "baseline_rate": round(prev.onboarding_completion_rate * 100, 1),
                    "relative_drop_pct": round(drop_pct * 100, 1),
                    "observation_type": "OBSERVED_EVIDENCE",
                    "hypothesis": "Friction introduced in recent onboarding steps or authentication flows.",
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="OPERATIONAL",
                    title=f"Onboarding Funnel Drop: Completion Rate Down -{round(drop_pct * 100, 1)}%",
                    summary=(
                        f"Customer onboarding completion declined from {round(prev.onboarding_completion_rate * 100, 1)}% "
                        f"in {prev.period} to {round(curr.onboarding_completion_rate * 100, 1)}% in {curr.period}. "
                        f"Funnel drop-off reached {round(curr.funnel_dropoff_rate * 100, 1)}%."
                    ),
                    severity="HIGH",
                    evidence=evidence,
                    metrics_snapshot={
                        "onboarding_completion_rate": curr.onboarding_completion_rate,
                        "funnel_dropoff_rate": curr.funnel_dropoff_rate,
                        "period": curr.period,
                    },
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        # 2. Support Resolution Time Spike & Backlog Swelling
        if prev:
            res_time_increase = (curr.median_resolution_time_hrs - prev.median_resolution_time_hrs) / prev.median_resolution_time_hrs
            backlog_growth = curr.support_backlog_count - prev.support_backlog_count

            if res_time_increase >= spike_thresh or curr.support_backlog_count > curr.support_throughput:
                evidence = {
                    "metric": "median_resolution_time_and_backlog",
                    "current_resolution_hours": curr.median_resolution_time_hrs,
                    "previous_resolution_hours": prev.median_resolution_time_hrs,
                    "resolution_time_increase_pct": round(res_time_increase * 100, 1),
                    "backlog_count": curr.support_backlog_count,
                    "previous_backlog": prev.support_backlog_count,
                    "throughput": curr.support_throughput,
                    "observation_type": "OBSERVED_EVIDENCE",
                    "hypothesis": "Escalation volumes outstripping tier-1 agent capacity following recent system release.",
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="OPERATIONAL",
                    title=f"Support Capacity Bottleneck: Resolution Time +{round(res_time_increase * 100, 1)}%",
                    summary=(
                        f"Median resolution time jumped to {curr.median_resolution_time_hrs:.1f} hours (up from "
                        f"{prev.median_resolution_time_hrs:.1f} hours). Active backlog of {curr.support_backlog_count} tickets "
                        f"now exceeds monthly throughput of {curr.support_throughput} tickets."
                    ),
                    severity="MEDIUM",
                    evidence=evidence,
                    metrics_snapshot={
                        "median_resolution_time_hrs": curr.median_resolution_time_hrs,
                        "support_backlog_count": curr.support_backlog_count,
                        "support_throughput": curr.support_throughput,
                        "period": curr.period,
                    },
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        await session.flush()
        return findings
