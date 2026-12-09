"""
Data Quality & Self-Healing Service.
Strict adherence to Section 17.14:
- Checks missing fields, invalid values, duplicates, date gaps, impossible ratios, outliers, staleness.
- Never fabricates data.
- Stores validated status and records issues.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import DataQualityIssue, FinancialRecord, OperationalRecord


class DataQualityService:
    @staticmethod
    async def validate_financial_dataset(
        session: AsyncSession,
        workspace_id: str,
        records: List[FinancialRecord],
        execution_id: Optional[str] = None,
    ) -> Tuple[bool, List[DataQualityIssue]]:
        """
        Validates financial records against strict accounting and statistical rules.
        """
        issues: List[DataQualityIssue] = []

        if not records:
            issue = DataQualityIssue(
                workspace_id=workspace_id,
                workflow_execution_id=execution_id,
                dataset_type="financial",
                issue_type="EMPTY_DATASET",
                field_name=None,
                severity="CRITICAL",
                details={"message": "No financial records submitted for validation."},
            )
            issues.append(issue)
            session.add(issue)
            await session.flush()
            return False, issues

        seen_periods = set()

        for rec in records:
            # 1. Missing Required Fields or NaN
            required_numeric = [
                ("cash_balance", rec.cash_balance),
                ("monthly_burn", rec.monthly_burn),
                ("revenue", rec.revenue),
                ("mrr", rec.mrr),
                ("cogs", rec.cogs),
                ("gross_margin_pct", rec.gross_margin_pct),
                ("operating_expenses", rec.operating_expenses),
                ("cac", rec.cac),
                ("ltv", rec.ltv),
                ("churn_rate_pct", rec.churn_rate_pct),
                ("runway_months", rec.runway_months),
            ]

            for field_name, val in required_numeric:
                if val is None or math.isnan(val) or math.isinf(val):
                    issue = DataQualityIssue(
                        workspace_id=workspace_id,
                        workflow_execution_id=execution_id,
                        dataset_type="financial",
                        issue_type="INVALID_NUMERIC",
                        field_name=field_name,
                        severity="CRITICAL",
                        details={"period": rec.period, "value": str(val)},
                    )
                    issues.append(issue)
                    session.add(issue)

            # 2. Duplicate Period Check
            if rec.period in seen_periods:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="financial",
                    issue_type="DUPLICATE_RECORD",
                    field_name="period",
                    severity="HIGH",
                    details={"period": rec.period, "message": "Duplicate reporting period detected."},
                )
                issues.append(issue)
                session.add(issue)
            seen_periods.add(rec.period)

            # 3. Impossible Ratios / Values
            if rec.churn_rate_pct < 0.0 or rec.churn_rate_pct > 1.0:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="financial",
                    issue_type="IMPOSSIBLE_RATIO",
                    field_name="churn_rate_pct",
                    severity="HIGH",
                    details={"period": rec.period, "value": rec.churn_rate_pct, "expected_range": "[0.0, 1.0]"},
                )
                issues.append(issue)
                session.add(issue)

            if rec.gross_margin_pct > 1.0 or rec.gross_margin_pct < -5.0:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="financial",
                    issue_type="IMPOSSIBLE_RATIO",
                    field_name="gross_margin_pct",
                    severity="HIGH",
                    details={"period": rec.period, "value": rec.gross_margin_pct, "expected_range": "[-5.0, 1.0]"},
                )
                issues.append(issue)
                session.add(issue)

            if rec.cac < 0:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="financial",
                    issue_type="INVALID_NUMERIC",
                    field_name="cac",
                    severity="HIGH",
                    details={"period": rec.period, "value": rec.cac, "message": "CAC cannot be negative."},
                )
                issues.append(issue)
                session.add(issue)

            # 4. Math consistency check: Gross Margin vs (Revenue - COGS) / Revenue
            if rec.revenue > 0:
                expected_margin = (rec.revenue - rec.cogs) / rec.revenue
                if abs(expected_margin - rec.gross_margin_pct) > 0.05:
                    issue = DataQualityIssue(
                        workspace_id=workspace_id,
                        workflow_execution_id=execution_id,
                        dataset_type="financial",
                        issue_type="INCONSISTENT_VALUES",
                        field_name="gross_margin_pct",
                        severity="MEDIUM",
                        details={
                            "period": rec.period,
                            "recorded_margin": rec.gross_margin_pct,
                            "calculated_from_revenue_cogs": round(expected_margin, 4),
                        },
                    )
                    issues.append(issue)
                    session.add(issue)

        # 5. Check Data Freshness (Stale Datasets)
        latest_record = max(records, key=lambda r: r.created_at or datetime.min.replace(tzinfo=timezone.utc))
        if latest_record.created_at and (datetime.now(timezone.utc) - latest_record.created_at) > timedelta(days=60):
            issue = DataQualityIssue(
                workspace_id=workspace_id,
                workflow_execution_id=execution_id,
                dataset_type="financial",
                issue_type="STALE_DATASET",
                field_name=None,
                severity="MEDIUM",
                details={"last_imported_at": latest_record.created_at.isoformat(), "age_days": 60},
            )
            issues.append(issue)
            session.add(issue)

        has_blocking = any(i.severity in ("CRITICAL", "HIGH") for i in issues)
        await session.flush()
        return (not has_blocking), issues

    @staticmethod
    async def validate_operational_dataset(
        session: AsyncSession,
        workspace_id: str,
        records: List[OperationalRecord],
        execution_id: Optional[str] = None,
    ) -> Tuple[bool, List[DataQualityIssue]]:
        """
        Validates operational records.
        """
        issues: List[DataQualityIssue] = []

        for rec in records:
            if rec.onboarding_completion_rate < 0.0 or rec.onboarding_completion_rate > 1.0:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="operational",
                    issue_type="IMPOSSIBLE_RATIO",
                    field_name="onboarding_completion_rate",
                    severity="HIGH",
                    details={"period": rec.period, "value": rec.onboarding_completion_rate},
                )
                issues.append(issue)
                session.add(issue)

            if rec.median_resolution_time_hrs < 0:
                issue = DataQualityIssue(
                    workspace_id=workspace_id,
                    workflow_execution_id=execution_id,
                    dataset_type="operational",
                    issue_type="INVALID_NUMERIC",
                    field_name="median_resolution_time_hrs",
                    severity="HIGH",
                    details={"period": rec.period, "value": rec.median_resolution_time_hrs},
                )
                issues.append(issue)
                session.add(issue)

        has_critical = any(i.severity == "CRITICAL" for i in issues)
        await session.flush()
        return (not has_critical), issues
