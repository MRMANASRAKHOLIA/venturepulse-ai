"""Database schema initialization and seed data for VenturePulse AI."""
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import engine, Base, AsyncSessionLocal
import app.db.base  # ensure all models are imported
from app.models.automation import (
    Workspace,
    AutomationWorkflow,
    WorkflowSchedule,
    WorkflowType,
    NotificationPreference,
    FinancialRecord,
    OperationalRecord,
    NewsArticle,
)


async def init_db() -> None:
    """Create all tables in the database."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created successfully!")


async def seed_demo_data() -> None:
    """Populate default startup workspace and continuous automation workflows."""
    async with AsyncSessionLocal() as session:
        # Check if already seeded
        from sqlalchemy import select
        res = await session.execute(select(Workspace).where(Workspace.slug == "novabyte-technologies"))
        existing = res.scalars().first()
        if existing:
            print("Demo data already seeded.")
            return

        # 1. Create Workspace
        workspace = Workspace(
            name="NovaByte Technologies",
            slug="novabyte-technologies",
            description="B2B AI Cloud Infrastructure Startup (Series A)",
            currency="USD",
        )
        session.add(workspace)
        await session.flush()

        # 2. Notification Preferences
        pref = NotificationPreference(
            workspace_id=workspace.id,
            channel="IN_APP",
            alert_threshold="MEDIUM",
            email_recipient="founder@novabyte.io",
            daily_digest_enabled=True,
            weekly_digest_enabled=True,
        )
        session.add(pref)

        # 3. Create Automated Workflows (Section 17.11 Templates)
        workflows_data = [
            {
                "name": "Startup Financial Health Monitor",
                "workflow_type": WorkflowType.FINANCIAL_MONITORING.value,
                "description": "Continuous monitoring of runway, net burn, CAC/LTV, and margin deterioration with automated scenario modeling.",
                "cron_expression": "0 8 * * *",
                "schedule_timezone": "Asia/Kolkata",
                "config": {
                    "runway_threshold_months": 6.0,
                    "burn_increase_threshold_pct": 0.20,
                    "gross_margin_decline_threshold_pct": 0.05,
                    "churn_increase_threshold_pct": 0.02,
                },
            },
            {
                "name": "Operational Bottleneck Detection",
                "workflow_type": WorkflowType.OPERATIONAL_BOTTLENECK.value,
                "description": "Analyzes onboarding funnels, support resolution times, and operational throughput to isolate workflow friction.",
                "cron_expression": "0 9 * * *",
                "schedule_timezone": "Asia/Kolkata",
                "config": {
                    "resolution_time_spike_threshold_pct": 0.25,
                    "funnel_dropoff_threshold_pct": 0.30,
                },
            },
            {
                "name": "Continuous Market News Intelligence",
                "workflow_type": WorkflowType.MARKET_NEWS_MONITORING.value,
                "description": "Continuous RSS & market monitoring for competitor launches, funding rounds, regulatory changes, and supplier risks.",
                "cron_expression": "0 */4 * * *",
                "schedule_timezone": "Asia/Kolkata",
                "config": {
                    "relevance_threshold": 0.60,
                    "materiality_strict": True,
                },
            },
            {
                "name": "Business Impact Investigator",
                "workflow_type": WorkflowType.CROSS_MODULE_INVESTIGATOR.value,
                "description": "Cross-module causal analysis correlating operational shifts, market events, and financial variances.",
                "cron_expression": "0 10 * * 1",  # Weekly on Monday
                "schedule_timezone": "Asia/Kolkata",
                "config": {
                    "auto_run_scenarios": True,
                },
            },
            {
                "name": "Weekly Investment Intelligence Report",
                "workflow_type": WorkflowType.WEEKLY_INVESTMENT_REPORT.value,
                "description": "Automated generation of comprehensive stakeholder briefing combining all analytical modules.",
                "cron_expression": "0 18 * * 5",  # Friday evening
                "schedule_timezone": "Asia/Kolkata",
                "config": {
                    "format": "structured_markdown",
                },
            },
        ]

        for w_data in workflows_data:
            wf = AutomationWorkflow(
                workspace_id=workspace.id,
                name=w_data["name"],
                workflow_type=w_data["workflow_type"],
                description=w_data["description"],
                cron_expression=w_data["cron_expression"],
                schedule_timezone=w_data["schedule_timezone"],
                monitored_workspaces=[workspace.id],
                config=w_data["config"],
                is_enabled=True,
                is_paused=False,
                next_run_at=datetime.now(timezone.utc) + timedelta(hours=6),
            )
            session.add(wf)
            await session.flush()

            # Add Schedule
            sched = WorkflowSchedule(
                workflow_id=wf.id,
                schedule_type="CRON",
                cron_expression=wf.cron_expression,
                timezone=wf.schedule_timezone,
                is_active=True,
                next_run_at=wf.next_run_at,
            )
            session.add(sched)

        # 4. Seed Historical and Latest Financial Records
        # Period 1: 3 months ago (Healthy)
        fin_prev = FinancialRecord(
            workspace_id=workspace.id,
            period="2026-08",
            cash_balance=1850000.0,
            monthly_burn=115000.0,
            revenue=140000.0,
            mrr=140000.0,
            arr=1680000.0,
            cogs=28000.0,
            gross_margin_pct=0.80,
            operating_expenses=227000.0,
            cac=420.0,
            ltv=2100.0,
            ltv_cac_ratio=5.0,
            churn_rate_pct=0.018,
            runway_months=16.1,
            is_validated=True,
            raw_payload={"source": "QuickBooks sync", "recorded_by": "Finance Ops"},
        )
        session.add(fin_prev)

        # Period 2: 2 months ago
        fin_mid = FinancialRecord(
            workspace_id=workspace.id,
            period="2026-09",
            cash_balance=1680000.0,
            monthly_burn=145000.0,
            revenue=148000.0,
            mrr=148000.0,
            arr=1776000.0,
            cogs=34000.0,
            gross_margin_pct=0.77,
            operating_expenses=259000.0,
            cac=510.0,
            ltv=1980.0,
            ltv_cac_ratio=3.88,
            churn_rate_pct=0.024,
            runway_months=11.6,
            is_validated=True,
            raw_payload={"source": "QuickBooks sync", "recorded_by": "Finance Ops"},
        )
        session.add(fin_mid)

        # Period 3: Latest month (showing burn acceleration, runway compression, CAC spike -> triggers alerts!)
        fin_curr = FinancialRecord(
            workspace_id=workspace.id,
            period="2026-10",
            cash_balance=1120000.0,
            monthly_burn=240000.0,  # Burn increased by 65%!
            revenue=152000.0,
            mrr=152000.0,
            arr=1824000.0,
            cogs=41000.0,
            gross_margin_pct=0.73,  # Deteriorating gross margin
            operating_expenses=351000.0,
            cac=690.0,              # Rising CAC
            ltv=1750.0,
            ltv_cac_ratio=2.53,     # Falling LTV/CAC
            churn_rate_pct=0.038,   # Rising churn
            runway_months=4.67,     # Runway compressed to < 5 months! Below 6.0 threshold!
            is_validated=True,
            raw_payload={"source": "QuickBooks sync", "recorded_by": "Finance Ops"},
        )
        session.add(fin_curr)

        # 5. Operational Records
        op_prev = OperationalRecord(
            workspace_id=workspace.id,
            period="2026-09",
            onboarding_completion_rate=0.82,
            median_resolution_time_hrs=3.2,
            support_backlog_count=24,
            support_throughput=85,
            funnel_dropoff_rate=0.18,
            cost_per_transaction=1.45,
            is_validated=True,
            raw_payload={"source": "Product Analytics & Zendesk"},
        )
        session.add(op_prev)

        op_curr = OperationalRecord(
            workspace_id=workspace.id,
            period="2026-10",
            onboarding_completion_rate=0.61,  # sharp drop
            median_resolution_time_hrs=7.8,   # sharp rise
            support_backlog_count=89,         # backlog swelling
            support_throughput=62,
            funnel_dropoff_rate=0.39,         # severe drop-off
            cost_per_transaction=2.30,
            is_validated=True,
            raw_payload={"source": "Product Analytics & Zendesk"},
        )
        session.add(op_curr)

        # 6. Seed Market News Articles
        news1 = NewsArticle(
            title="Hyperscalers Cut Cloud AI Inference Pricing by 25% Amid New Architecture Rollout",
            url="https://techfinance.example.com/ai-inference-price-war-2026",
            source="TechFinance Wire",
            summary="Major cloud infrastructure providers announced aggressive price cuts for enterprise AI model inference, intensifying competition for independent cloud orchestration platforms.",
            published_at=datetime.now(timezone.utc) - timedelta(days=2),
            entities=["Cloud Infrastructure", "AI Inference", "Pricing War"],
            sentiment_score=-0.45,
            sentiment_label="NEGATIVE",
            topic="Competitor & Market Pricing",
            relevance_scores={workspace.id: 0.88},
            is_material=True,
        )
        session.add(news1)

        news2 = NewsArticle(
            title="Enterprise Cloud Security Compliance Standard ISO-42001 Takes Effect in Q4",
            url="https://regulatory.example.com/iso-42001-cloud-ai-mandate",
            source="Enterprise Standards Bulletin",
            summary="Enterprises deploying third-party AI orchestration APIs will require compliance certification, creating longer sales cycles but defensibility for certified vendors.",
            published_at=datetime.now(timezone.utc) - timedelta(days=5),
            entities=["ISO-42001", "Compliance", "Enterprise Sales"],
            sentiment_score=0.15,
            sentiment_label="NEUTRAL",
            topic="Regulatory changes",
            relevance_scores={workspace.id: 0.72},
            is_material=True,
        )
        session.add(news2)

        await session.commit()
        print(f"Demo data seeded successfully for workspace: {workspace.name} (id: {workspace.id})")


async def main():
    await init_db()
    await seed_demo_data()

if __name__ == "__main__":
    asyncio.run(main())
