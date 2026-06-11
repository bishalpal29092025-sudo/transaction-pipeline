from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class JobCreateResponse(BaseModel):
    job_id: str
    status: str
    message: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    filename: str
    row_count_raw: int
    row_count_clean: int
    created_at: datetime
    completed_at: Optional[datetime]
    summary: Optional[dict] = None


class TransactionOut(BaseModel):
    id: int
    txn_id: Optional[str]
    date: Optional[str]
    merchant: Optional[str]
    amount: Optional[float]
    currency: Optional[str]
    status: Optional[str]
    category: Optional[str]
    account_id: Optional[str]
    notes: Optional[str]
    is_anomaly: bool
    anomaly_reason: Optional[str]
    llm_category: Optional[str]

    class Config:
        from_attributes = True


class JobSummaryOut(BaseModel):
    total_spend_inr: float
    total_spend_usd: float
    top_merchants: Optional[Any]
    anomaly_count: int
    narrative: Optional[str]
    risk_level: Optional[str]


class JobResultsResponse(BaseModel):
    job_id: str
    status: str
    transactions: List[TransactionOut]
    summary: Optional[JobSummaryOut]


class JobListItem(BaseModel):
    job_id: str
    status: str
    filename: str
    row_count_raw: int
    created_at: datetime

    class Config:
        from_attributes = True