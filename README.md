# Transaction Processing Pipeline

AI-powered transaction processing pipeline built with FastAPI, Celery, PostgreSQL (Neon), and Redis (Upstash).

## Stack
- **API**: FastAPI
- **Queue**: Celery + Redis (Upstash)
- **Database**: PostgreSQL (Neon)
- **LLM**: Gemini 1.5 Flash
- **Containerisation**: Docker + Docker Compose

## Setup

1. Clone the repo:
```bash
git clone <your-repo-url>
cd transaction-pipeline
```

2. Create `.env` file:
```env
DATABASE_URL=postgresql://...neon.tech/neondb?sslmode=require
REDIS_URL=rediss://default:...upstash.io:6379
GEMINI_API_KEY=your_gemini_key
```

3. Start the system:
```bash
docker compose up --build
```

## API Endpoints

### Upload CSV
```bash
curl -X POST http://localhost:8000/jobs/upload \
  -F "file=@transactions.csv"
```

### Check Job Status
```bash
curl http://localhost:8000/jobs/{job_id}/status
```

### Get Full Results
```bash
curl http://localhost:8000/jobs/{job_id}/results
```

### List All Jobs
```bash
curl http://localhost:8000/jobs
```

## Processing Pipeline

1. **Data Cleaning** — normalize dates, strip currency symbols, uppercase status, fill missing categories, remove duplicates
2. **Anomaly Detection** — flag amounts exceeding 3x account median, flag USD on domestic-only merchants
3. **LLM Classification** — batch classify uncategorised transactions via Gemini
4. **Narrative Summary** — generate spend summary with risk level
5. **Retry Logic** — exponential backoff on LLM failures

## Interactive Docs

```
http://localhost:8000/docs
```