"""
Market News Monitoring Service.
Implements Section 17.5: Continuously scheduled news intelligence pipeline.
Handles deduplication, entity extraction, sentiment analysis, topic tagging,
relevance scoring per workspace, and materiality evaluation with source provenance.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.automation import AutomationFinding, NewsArticle, Workspace


class NewsMonitoringService:
    TOPICS = [
        "Funding and fundraising",
        "Regulatory changes",
        "Competitor launches",
        "Industry consolidation",
        "Demand changes",
        "Supplier and input costs",
        "Partnerships",
        "Product launches",
        "Leadership changes",
        "Sector-specific risks",
    ]

    @staticmethod
    def extract_entities_and_sentiment(title: str, summary: str) -> Tuple[List[str], float, str, str]:
        """
        Deterministic, financial-sentiment & entity extraction engine.
        Can be augmented by external LLM, but defaults to deterministic rule engine.
        """
        combined = f"{title} {summary}".lower()
        entities = []

        keywords = {
            "Cloud Infrastructure": ["cloud", "aws", "azure", "gcp", "datacenter", "infrastructure", "server"],
            "AI Inference": ["inference", "llm", "foundation model", "gpu", "nvidia", "ai model"],
            "Enterprise Security": ["compliance", "iso-42001", "soc2", "gdpr", "security", "audit"],
            "Fintech & Payments": ["payment", "fintech", "stripe", "banking", "interchange"],
            "SaaS Unit Economics": ["pricing", "subscription", "churn", "mrr", "arr", "seat"],
        }
        for entity_name, terms in keywords.items():
            if any(t in combined for t in terms):
                entities.append(entity_name)

        # Financial Sentiment Scoring
        negative_signals = [
            "cut", "slashed", "downturn", "fall", "decline", "layoff", "risk", "breach", "war", "investigation",
            "slowdown", "delay", "lawsuit", "failure", "drop", "loss"
        ]
        positive_signals = [
            "grow", "surge", "raise", "funding", "partnership", "breakthrough", "profit", "expansion",
            "patent", "win", "approved", "opportunity"
        ]

        neg_count = sum(1 for w in negative_signals if re.search(r"\b" + re.escape(w), combined))
        pos_count = sum(1 for w in positive_signals if re.search(r"\b" + re.escape(w), combined))

        total = neg_count + pos_count
        if total == 0:
            score = 0.0
            label = "NEUTRAL"
        else:
            score = round((pos_count - neg_count) / total, 2)
            if score >= 0.2:
                label = "POSITIVE"
            elif score <= -0.2:
                label = "NEGATIVE"
            else:
                label = "NEUTRAL"

        # Topic detection
        if any(w in combined for w in ["price", "cut", "competitor", "launch", "pricing war"]):
            topic = "Competitor launches"
        elif any(w in combined for w in ["iso", "regulation", "compliance", "law", "standard"]):
            topic = "Regulatory changes"
        elif any(w in combined for w in ["round", "raise", "series a", "series b", "venture", "valuation"]):
            topic = "Funding and fundraising"
        elif any(w in combined for w in ["partnership", "collaboration", "integrate"]):
            topic = "Partnerships"
        else:
            topic = "Sector-specific risks"

        return entities, score, label, topic

    @staticmethod
    async def ingest_article(
        session: AsyncSession,
        title: str,
        url: str,
        source: str,
        summary: str,
        published_at: Optional[datetime] = None,
    ) -> Optional[NewsArticle]:
        """
        Deduplicates by URL and stores normalized article metadata.
        """
        res = await session.execute(select(NewsArticle).where(NewsArticle.url == url))
        existing = res.scalars().first()
        if existing:
            return None  # Deduplicated

        entities, sentiment_score, sentiment_label, topic = NewsMonitoringService.extract_entities_and_sentiment(title, summary)

        # Evaluate relevance across workspaces
        ws_res = await session.execute(select(Workspace))
        workspaces = ws_res.scalars().all()
        relevance_scores = {}

        for ws in workspaces:
            # Score based on keyword overlap with workspace description
            desc_words = set(ws.description.lower().split()) if ws.description else set()
            title_words = set(title.lower().split())
            overlap = len(desc_words.intersection(title_words))
            relevance = min(1.0, round(0.5 + (overlap * 0.15), 2))
            relevance_scores[ws.id] = relevance

        is_material = any(score >= 0.65 for score in relevance_scores.values()) and (abs(sentiment_score) >= 0.3 or "pricing" in title.lower())

        article = NewsArticle(
            title=title,
            url=url,
            source=source,
            summary=summary,
            published_at=published_at or datetime.now(timezone.utc),
            entities=entities,
            sentiment_score=sentiment_score,
            sentiment_label=sentiment_label,
            topic=topic,
            relevance_scores=relevance_scores,
            is_material=is_material,
        )
        session.add(article)
        await session.flush()
        return article

    @staticmethod
    async def evaluate_market_findings(
        session: AsyncSession,
        workspace_id: str,
        execution_id: Optional[str] = None,
    ) -> List[AutomationFinding]:
        """
        Finds material articles relevant to the workspace that haven't been linked to findings yet.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        res = await session.execute(
            select(NewsArticle)
            .where(and_(NewsArticle.is_material == True, NewsArticle.created_at >= cutoff))
            .order_by(NewsArticle.created_at.desc())
        )
        articles = res.scalars().all()

        findings: List[AutomationFinding] = []
        for art in articles:
            score = art.relevance_scores.get(workspace_id, 0.0)
            if score >= 0.60:
                evidence = {
                    "article_id": art.id,
                    "title": art.title,
                    "source_url": art.url,
                    "publisher": art.source,
                    "relevance_score": score,
                    "sentiment_score": art.sentiment_score,
                    "sentiment_label": art.sentiment_label,
                    "entities": art.entities,
                    "topic": art.topic,
                }
                finding = AutomationFinding(
                    workflow_execution_id=execution_id,
                    workspace_id=workspace_id,
                    finding_type="MARKET",
                    title=f"Material Market Event: {art.title[:80]}...",
                    summary=(
                        f"External market development detected in topic '{art.topic}' with relevance score {score:.2f}. "
                        f"Sentiment scored at {art.sentiment_label} ({art.sentiment_score:+0.2f}). Source: {art.source}."
                    ),
                    severity="HIGH" if abs(art.sentiment_score) >= 0.4 else "MEDIUM",
                    evidence=evidence,
                    metrics_snapshot={"relevance": score, "sentiment": art.sentiment_score},
                    status="AWAITING_REVIEW",
                )
                findings.append(finding)
                session.add(finding)

        await session.flush()
        return findings
