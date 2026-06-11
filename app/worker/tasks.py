from app.worker.celery_app import celery
from app.database import SessionLocal
from app.models import Job, Transaction, JobSummary
from app.services.cleaner import clean_csv
from app.services.anomaly import detect_anomalies
from app.services.llm import classify_transactions, generate_narrative
from datetime import datetime


@celery.task(name="process_csv_job")
def process_csv_job(job_id: str, csv_content: str):
    db = SessionLocal()

    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return

        job.status = "processing"
        db.commit()

        # Step 1: Clean the data
        raw_df, clean_df = clean_csv(csv_content)

        job.row_count_raw = len(raw_df)
        job.row_count_clean = len(clean_df)
        db.commit()

        # Step 2: Detect anomalies
        clean_df = detect_anomalies(clean_df)

        # Step 3: LLM classification for missing categories
        clean_df = classify_transactions(clean_df)

        # Step 4: Save transactions to DB
        for _, row in clean_df.iterrows():
            txn = Transaction(
                job_id=job_id,
                txn_id=row["txn_id"] if row["txn_id"] and str(row["txn_id"]) != "nan" else None,
                date=str(row["date"]) if row["date"] and str(row["date"]) != "nan" else None,
                merchant=str(row["merchant"]) if str(row["merchant"]) != "nan" else None,
                amount=float(row["amount"]) if row["amount"] is not None and str(row["amount"]) != "nan" else None,
                currency=str(row["currency"]) if str(row["currency"]) != "nan" else None,
                status=str(row["status"]) if str(row["status"]) != "nan" else None,
                category=str(row["category"]) if str(row["category"]) != "nan" else None,
                account_id=str(row["account_id"]) if str(row["account_id"]) != "nan" else None,
                notes=str(row["notes"]) if str(row["notes"]) != "nan" else None,
                is_anomaly=bool(row["is_anomaly"]),
                anomaly_reason=str(row["anomaly_reason"]) if str(row["anomaly_reason"]) not in ["nan", "None"] else None,
                llm_category=str(row["llm_category"]) if str(row["llm_category"]) not in ["nan", "None"] else None,
                llm_failed=bool(row["llm_failed"]),
            )
            db.add(txn)

        db.commit()

        # Step 5: Generate LLM narrative summary
        summary_data = generate_narrative(clean_df)

        summary = JobSummary(
            job_id=job_id,
            total_spend_inr=summary_data.get("total_spend_inr", 0.0),
            total_spend_usd=summary_data.get("total_spend_usd", 0.0),
            top_merchants=summary_data.get("top_merchants", []),
            anomaly_count=summary_data.get("anomaly_count", 0),
            narrative=summary_data.get("narrative", ""),
            risk_level=summary_data.get("risk_level", "low"),
        )
        db.add(summary)

        job.status = "completed"
        job.completed_at = datetime.utcnow()
        db.commit()

    except Exception as e:
        db.rollback()
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = "failed"
            job.error_message = str(e)
            db.commit()
        raise e

    finally:
        db.close()