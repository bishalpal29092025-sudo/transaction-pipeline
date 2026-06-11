from fastapi import FastAPI
from app.database import engine, Base
from app.routers import jobs

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Transaction Processing Pipeline",
    description="AI-powered transaction processing with async job queue",
    version="1.0.0"
)

app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])


@app.get("/")
def root():
    return {"message": "Transaction Pipeline API is running"}