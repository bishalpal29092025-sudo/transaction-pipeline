import uuid
import os
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models import Job, Transaction, JobSummary
from app.schemas import (
    JobCreateResponse,
    JobStatusResponse,
    JobResultsResponse,
    JobListItem,
    TransactionOut,
    JobSummaryOut,
)
from app.worker.tasks import process_csv_job

router = APIRouter()


@router.post("/upload", response_model=JobCreateResponse)
async def upload_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    contents = await file.read()

    job_id = str(uuid.uuid4())

    job = Job(
        id=job_id,
        filename=file.filename,
        status="pending",
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    process_csv_job.delay(job_id, contents.decode("utf-8"))

    return JobCreateResponse(
        job_id=job_id,
        status="pending",
        message="Job created and queued for processing"
    )


@router.get("", response_model=list[JobListItem])
def list_jobs(
    status: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)
    jobs = query.order_by(Job.created_at.desc()).all()

    return [
        JobListItem(
            job_id=job.id,
            status=job.status,
            filename=job.filename,
            row_count_raw=job.row_count_raw or 0,
            created_at=job.created_at,
        )
        for job in jobs
    ]


@router.get("/{job_id}/status", response_model=JobStatusResponse)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    summary_data = None
    if job.status == "completed" and job.summary:
        summary_data = {
            "total_spend_inr": job.summary.total_spend_inr,
            "total_spend_usd": job.summary.total_spend_usd,
            "anomaly_count": job.summary.anomaly_count,
            "risk_level": job.summary.risk_level,
            "narrative": job.summary.narrative,
            "top_merchants": job.summary.top_merchants,
        }

    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        filename=job.filename,
        row_count_raw=job.row_count_raw or 0,
        row_count_clean=job.row_count_clean or 0,
        created_at=job.created_at,
        completed_at=job.completed_at,
        summary=summary_data,
    )


@router.get("/{job_id}/results", response_model=JobResultsResponse)
def get_job_results(job_id: str, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Job is not completed yet. Current status: {job.status}"
        )

    transactions = db.query(Transaction).filter(Transaction.job_id == job_id).all()

    summary = None
    if job.summary:
        summary = JobSummaryOut(
            total_spend_inr=job.summary.total_spend_inr,
            total_spend_usd=job.summary.total_spend_usd,
            top_merchants=job.summary.top_merchants,
            anomaly_count=job.summary.anomaly_count,
            narrative=job.summary.narrative,
            risk_level=job.summary.risk_level,
        )

    return JobResultsResponse(
        job_id=job_id,
        status=job.status,
        transactions=[TransactionOut.model_validate(t) for t in transactions],
        summary=summary,
    )