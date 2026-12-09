"""
Scenario Simulation Service.
Implements Section 17.8: Automated scenario generation.
Deterministic mathematical projections for cash runway, burn variations, gross margin shifts,
and multi-factor sensitivity without modifying official financial records.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import FinancialRecord, ScenarioRun


class ScenarioSimulationService:
    @staticmethod
    def calculate_scenario_projection(
        baseline: FinancialRecord,
        burn_adjustment_pct: float = 0.0,
        revenue_growth_adjustment_pct: float = 0.0,
        margin_delta_points: float = 0.0,
        months_horizon: int = 12,
    ) -> Dict[str, Any]:
        """
        Deterministic scenario computation over a projection horizon.
        """
        base_cash = baseline.cash_balance
        base_burn = baseline.monthly_burn
        base_rev = baseline.revenue
        base_margin = baseline.gross_margin_pct

        new_burn = max(1000.0, base_burn * (1.0 + burn_adjustment_pct))
        new_rev = max(0.0, base_rev * (1.0 + revenue_growth_adjustment_pct))
        new_margin = max(0.05, min(0.99, base_margin + margin_delta_points))

        # Projected Runway
        new_runway = round(base_cash / new_burn, 2)
        runway_diff = round(new_runway - baseline.runway_months, 2)

        # 12-month projected cash position
        projected_cash_at_horizon = round(base_cash - (new_burn * months_horizon), 2)

        # Break-even estimation: months until new_rev * new_margin covers operating expenses
        projected_opex = baseline.operating_expenses * (1.0 + burn_adjustment_pct)
        gross_profit = new_rev * new_margin
        is_break_even = gross_profit >= projected_opex
        break_even_gap = round(projected_opex - gross_profit, 2)

        return {
            "projected_monthly_burn": round(new_burn, 2),
            "projected_monthly_revenue": round(new_rev, 2),
            "projected_gross_margin_pct": round(new_margin, 4),
            "projected_runway_months": new_runway,
            "runway_extension_months": runway_diff,
            "projected_cash_after_horizon": projected_cash_at_horizon,
            "break_even_achieved": is_break_even,
            "monthly_operating_gap": break_even_gap,
            "horizon_months": months_horizon,
        }

    @staticmethod
    async def generate_automated_intervention_scenarios(
        session: AsyncSession,
        workspace_id: str,
        execution_id: Optional[str] = None,
    ) -> List[ScenarioRun]:
        """
        Automatically generates standardized sensitivity scenarios based on latest validated data.
        """
        res = await session.execute(
            select(FinancialRecord)
            .where(FinancialRecord.workspace_id == workspace_id)
            .order_by(desc(FinancialRecord.period))
            .limit(1)
        )
        latest = res.scalars().first()
        if not latest:
            return []

        scenarios_to_run = [
            {
                "name": "Cost Intervention: 15% Burn Reduction & Hiring Pause",
                "description": "Simulates immediate 15% reduction in non-essential operating expenditures to preserve liquidity.",
                "burn_adj": -0.15,
                "rev_adj": 0.0,
                "margin_delta": 0.0,
            },
            {
                "name": "Growth Acceleration: 10% Revenue Expansion",
                "description": "Simulates improved sales conversion and enterprise contract closes lifting monthly top-line by 10%.",
                "burn_adj": 0.0,
                "rev_adj": 0.10,
                "margin_delta": 0.02,
            },
            {
                "name": "Adverse Sensitivity: 10% Revenue Slowdown + 10% Burn Drift",
                "description": "Dual downside stress-test simulating delayed deal cycles coupled with unconstrained cloud compute expenditures.",
                "burn_adj": 0.10,
                "rev_adj": -0.10,
                "margin_delta": -0.04,
            },
        ]

        saved_scenarios: List[ScenarioRun] = []
        for s_def in scenarios_to_run:
            results = ScenarioSimulationService.calculate_scenario_projection(
                baseline=latest,
                burn_adjustment_pct=s_def["burn_adj"],
                revenue_growth_adjustment_pct=s_def["rev_adj"],
                margin_delta_points=s_def["margin_delta"],
            )

            scenario = ScenarioRun(
                workspace_id=workspace_id,
                workflow_execution_id=execution_id,
                name=s_def["name"],
                description=s_def["description"],
                baseline_assumptions={
                    "period": latest.period,
                    "cash_balance": latest.cash_balance,
                    "monthly_burn": latest.monthly_burn,
                    "revenue": latest.revenue,
                    "gross_margin_pct": latest.gross_margin_pct,
                    "runway_months": latest.runway_months,
                },
                changed_assumptions={
                    "burn_adjustment_pct": s_def["burn_adj"],
                    "revenue_growth_adjustment_pct": s_def["rev_adj"],
                    "gross_margin_delta": s_def["margin_delta"],
                },
                reporting_period=latest.period,
                calculation_method="Deterministic Horizon Cash-Flow Simulation",
                cash_and_runway_impact={
                    "baseline_runway": latest.runway_months,
                    "projected_runway": results["projected_runway_months"],
                    "delta_months": results["runway_extension_months"],
                    "cash_after_12m": results["projected_cash_after_horizon"],
                },
                revenue_and_burn_impact={
                    "projected_burn": results["projected_monthly_burn"],
                    "projected_revenue": results["projected_monthly_revenue"],
                    "projected_margin": results["projected_gross_margin_pct"],
                },
                break_even_impact={
                    "break_even_achieved": results["break_even_achieved"],
                    "operating_gap_monthly": results["monthly_operating_gap"],
                },
                missing_inputs=["Granular department-level headcount breakdown"],
                uncertainty_notes="Assumes linear burn reduction without severance or transition friction penalties.",
                is_official_assumption=False,
            )
            session.add(scenario)
            saved_scenarios.append(scenario)

        await session.flush()
        return saved_scenarios
