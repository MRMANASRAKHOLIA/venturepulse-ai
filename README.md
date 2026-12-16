<div align="center">
  <img src="./docs/assets/hero.svg" alt="VenturePulse AI" width="100%" />
</div>

<br />

<div align="center">

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/MRMANASRAKHOLIA/venturepulse-ai)
[![GitHub Stars](https://img.shields.io/github/stars/MRMANASRAKHOLIA/venturepulse-ai?style=flat&color=00e5a3)](https://github.com/MRMANASRAKHOLIA/venturepulse-ai/stargazers)
[![Last Commit](https://img.shields.io/github/last-commit/MRMANASRAKHOLIA/venturepulse-ai?color=38bdf8)](https://github.com/MRMANASRAKHOLIA/venturepulse-ai/commits/main)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-AsyncPG-4169e1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

</div>

# VenturePulse AI

**Autonomous Intelligence & Business Analytics Platform.**

VenturePulse AI is a full-stack platform that researches, analyzes, and monitors ventures automatically. It combines AI analyst agents, scheduled automation workflows, and a dashboard UI to turn raw business data into findings, recommendations, and generated reports — with approvals, audit logs, and data-quality checks built in.

## Features

- **Workspaces** – organized containers for each venture/company under research.
- **Analysis services** – financial, news, scenario, and operations analysis with AI-backed recommendations.
- **AI analyst agents** (`services/agents`) – automated research and insight generation.
- **Automation engine** – background scheduler (`WorkflowScheduler`) that runs workflows, records executions, and can retry failures.
- **Governance** – approval requests, audit logging, data-quality issue tracking, and notifications.
- **Reports** – on-demand report generation from analysis outputs.
- **Frontend SPA** – dashboard UI served directly by the FastAPI app.

## Project Structure

```
project-venture/
├── backend/
│   └── app/
│       ├── main.py               # FastAPI entrypoint (serves API + frontend)
│       ├── api/v1/endpoints/      # workspaces, automation routers
│       ├── core/                  # config, security
│       ├── db/                    # session, init/seed
│       ├── models/                # SQLAlchemy models
│       ├── schemas/               # Pydantic schemas
│       └── services/
│           ├── analysis/          # financial, news, scenario, operations, recommendations
│           ├── agents/            # AI analyst agents
│           ├── automation/        # orchestrator, approvals, audit, notifications, data quality
│           └── reports/           # report generation
├── frontend/                      # static SPA (index.html + src/)
├── tests/                         # e2e tests
├── migrations/                    # DB migrations
├── scripts/                       # utility scripts
├── requirements.txt
└── README.md
```

## Tech Stack

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL (asyncpg)
- **Auth:** python-jose (JWT), passlib
- **Frontend:** HTML + Tailwind CSS (CDN), vanilla JS
- **Testing:** pytest

## Quick Start

### 1. Clone & install

```bash
git clone <your-repo-url>
cd project-venture
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp backend/.env.example backend/.env
# edit backend/.env — set DATABASE_URL and SECRET_KEY
```

### 3. Run the server

```bash
cd backend
uvicorn app.main:app --reload
```

On startup the app creates the DB schema, seeds demo data, and starts the background workflow scheduler.

- **API docs:** http://localhost:8000/docs
- **App:** http://localhost:8000/ (frontend is mounted at `/`)
- **Health check:** http://localhost:8000/health

### 4. Run tests

```bash
pytest
```

<details>
<summary><b>🔌 API Overview &amp; Environment Variables</b></summary>

### API Overview (`/api/v1`)

| Area | Key endpoints |
|------|---------------|
| Automation | `GET /overview`, `GET/POST /workflows`, `POST /workflows/{id}/run`, `GET /executions`, `POST /executions/{id}/retry` |
| Intelligence | `GET /findings`, `GET /recommendations`, `GET /scenarios` |
| Governance | `GET /approvals`, `POST /approvals/{id}/action`, `GET /notifications`, `GET /data-quality-issues` |
| Reports | `GET /reports`, `POST /reports/generate` |
| Workspaces | workspace CRUD under `/workspaces` |

### Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string (asyncpg) |
| `REDIS_URL` / `CELERY_*` | Redis / Celery broker settings |
| `SECRET_KEY` | JWT signing key — **required in production** |
| `DEBUG` | Enable debug mode |
| `SCHEDULER_TIMEZONE` | Timezone for the workflow scheduler |
| `AI_PROVIDER` | AI provider setting (`none` = offline demo) |
| `DEMO_MODE` | Seed demo data on startup |

> ⚠️ `backend/.env` is git-ignored. Never commit real secrets.

</details>

## License

All rights reserved.

---

## Star History

<div align="center">
  <a href="https://star-history.com/#MRMANASRAKHOLIA/venturepulse-ai&Date">
    <img src="https://api.star-history.com/svg?repos=MRMANASRAKHOLIA/venturepulse-ai&type=Date" alt="Star History Chart" width="100%" />
  </a>
</div>
