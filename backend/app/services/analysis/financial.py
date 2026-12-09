"""
Financial Analysis Service.
Implements Section 17.3: Autonomous workflow: startup financial monitoring.
Deterministic calculations, relative/absolute delta checks, and evidence-backed finding generation.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import AutomationFinding, FinancialRecord


class FinancialAnalysisService:
    @staticmethod
    def calculate_runway(cash_balance: float, monthly_burn: float) -> float:
        """Deterministic runway calculation in months."""
        if monthly_burn <= 0:
            return 999.0  # Profitable or cash positive
        return round(cash_balance / monthly_burn, 2)

    @staticmethod
    def calculate_ltv_cac(ltv: float, cac: float) -> float:
        """Deterministic LTV:CAC ratio."""
        if cac <= 0:
            return 0.0
        return round(ltv / cac, 2)

    @staticmethod
    def calculate_gross_margin_pct(revenue: float, cogs: float) -> float:
        """Deterministic gross margin percentage."""
        if revenue <= 0:
            return 0.0
        return round((revenue - cogs) / revenue, 4)

    @staticmethod
    async def analyze_financial_health(
        session: AsyncSession,
        workspace_id: str,
        threshold_config: Optional[Dict[str, Any]] = None,
        execution_id: Optional[str] = None,
    ) -> List[AutomationFinding]:
        """
        Retrieves historical records, calculates deltas, evaluates against thresholds,
        and generates structured, evidence-backed findings.
        """
        cfg = threshold_config or {}
        runway_thresh = cfg.get("runway_threshold_months", 6.0)
        burn_spike_thresh = cfg.get("burn_increase_threshold_pct", 0.20)
        margin_decline_thresh = cfg.get("gross_margin_decline_threshold_pct", 0.05)
        churn_spike_thresh = cfg.get("churn_increase_threshold_pct", 0.02)
        cac_spike_thresh = cfg.get("cac_increase_threshold_pct", 0.15)

        # Retrieve last 3 periods sorted by created_at / period
        query = (
            select(FinancialRecord)
            .where(FinancialRecord.workspace_id == workspace_id)
            .order_by(desc(FinancialRecord.period))
            .limit(3)
        )
        res = await session.execute(query)
        records = res.scalars().all()

        if len(records) < 1:
            return []

        curr = records[0]
        prev = records[1] if len(records) > 1 else None

        findings: List[AutomationFinding] = []

        # 1. Runway Compression Alert
        calculated_runway = FinancialAnalysisService.calculate_runway(curr.cash_balance, curr.monthly_burn)
        if calculated_runway <= runway_thresh:
            runway_delta = (
                round(calculated_runway - prev.runway_months, 2) if prev else 0.0
            )
            evidence = {
                "metric": "runway_months",
                "measured_value": calculated_runway,
                "previous_value": prev.runway_months if prev else None,
                "threshold": runway_thresh,
                "cash_balance": curr.cash_balance,
                "monthly_burn": curr.monthly_burn,
                "runway_delta_months": runway_delta,
            }
            finding = AutomationFinding(
                workflow_execution_id=execution_id,
                workspace_id=workspace_id,
                finding_type="FINANCIAL",
                title=f"Critical Runway Compression: {calculated_runway} Months Remaining",
                summary=(
                    f"Measured cash runway has contracted to {calculated_runway} months, breach of the {runway_thresh} "
                    f"month policy threshold. Net monthly burn increased to ${curr.monthly_burn:,.0f} against a cash balance "
                    f"of ${curr.cash_balance:,.0f}."
                ),
                severity="CRITICAL" if calculated_runway < 4.0 else "HIGH",
                evidence=evidence,
                metrics_snapshot={
                    "cash_balance": curr.cash_balance,
                    "monthly_burn": curr.monthly_burn,
                    "runway_months": calculated_runway,
                    "period": curr.period,
                },
                status="AWAITING_REVIEW",
            )
            findings.append(finding)
            session.add(finding)

        # 2. Net Burn Acceleration Check
        if prev and prev.monthly_burn > 0:
            burn_pct_change = (curr.monthly_burn - prev.monthly_burn) / prev.monthly_burn
            if burn_pct_change >= burn_spike_thresh:
                evidence = {
                    "metric": "monthly_burn",
                    "current_burn": curr.monthly_burn,
                    "previous_burn": prev.monthly_burn,
                    "pct_change": round(burn_pct_change * 100, 2),
                    "threshold_pct": round(burn_spike_thresh * 100, 2),
                    "opex": curr.operating_expenses,
                    "prev_opex": prev.operating_expenses,
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="FINANCIAL",
                    title=f"Net Burn Acceleration: +{round(burn_pct_change * 100, 1)}% Month-over-Month",
                    summary=(
                        f"Monthly cash burn escalated from ${prev.monthly_burn:,.0f} in {prev.period} to "
                        f"${curr.monthly_burn:,.0f} in {curr.period} (+{round(burn_pct_change * 100, 1)}%). Operating expenses "
                        f"expanded from ${prev.operating_expenses:,.0f} to ${curr.operating_expenses:,.0f}."
                    ),
                    severity="HIGH",
                    evidence=evidence,
                    metrics_snapshot={
                        "current_burn": curr.monthly_burn,
                        "previous_burn": prev.monthly_burn,
                        "operating_expenses": curr.operating_expenses,
                        "period": curr.period,
                    },
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        # 3. Gross Margin Deterioration Check
        if prev:
            margin_diff = prev.gross_margin_pct - curr.gross_margin_pct
            if margin_diff >= margin_decline_thresh:
                evidence = {
                    "metric": "gross_margin_pct",
                    "current_margin_pct": round(curr.gross_margin_pct * 100, 2),
                    "previous_margin_pct": round(prev.gross_margin_pct * 100, 2),
                    "decline_points": round(margin_diff * 100, 2),
                    "cogs": curr.cogs,
                    "prev_cogs": prev.cogs,
                    "revenue": curr.revenue,
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="FINANCIAL",
                    title=f"Gross Margin Contraction: -{round(margin_diff * 100, 1)} Percentage Points",
                    summary=(
                        f"Gross margin contracted by {round(margin_diff * 100, 1)} percentage points to "
                        f"{round(curr.gross_margin_pct * 100, 1)}% in {curr.period}. Driven by COGS increasing to "
                        f"${curr.cogs:,.0f} faster than top-line revenue growth."
                    ),
                    severity="MEDIUM",
                    evidence=evidence,
                    metrics_snapshot={
                        "gross_margin_pct": curr.gross_margin_pct,
                        "cogs": curr.cogs,
                        "revenue": curr.revenue,
                        "period": curr.period,
                    },
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        # 4. CAC Spike & LTV/CAC Degradation
        if prev and prev.cac > 0:
            cac_increase_pct = (curr.cac - prev.cac) / prev.cac
            if cac_increase_pct >= cac_spike_thresh or curr.ltv_cac_ratio < 3.0:
                evidence = {
                    "metric": "cac_and_ltv_cac",
                    "current_cac": curr.cac,
                    "previous_cac": prev.cac,
                    "cac_pct_increase": round(cac_increase_pct * 100, 2),
                    "current_ltv_cac": curr.ltv_cac_ratio,
                    "previous_ltv_cac": prev.ltv_cac_ratio,
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="FINANCIAL",
                    title=f"Customer Acquisition Cost Deterioration: CAC +{round(cac_increase_pct * 100, 1)}%",
                    summary=(
                        f"Blended CAC surged to ${curr.cac:.0f} (+{round(cac_increase_pct * 100, 1)}%), depressing "
                        f"LTV/CAC ratio to {curr.ltv_cac_ratio:.2f}x (down from {prev.ltv_cac_ratio:.2f}x)."
                    ),
                    severity="MEDIUM",
                    evidence=evidence,
                    metrics_snapshot={
                        "cac": curr.cac,
                        "ltv": curr.ltv,
                        "ltv_cac_ratio": curr.ltv_cac_ratio,
                        "period": curr.period,
                    },
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        await session.flush()
        return findings
