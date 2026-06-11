import os
import json
import time
import httpx
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

VALID_CATEGORIES = [
    "Food", "Shopping", "Travel", "Transport",
    "Utilities", "Cash Withdrawal", "Entertainment", "Other"
]


def call_gemini(prompt: str, retries: int = 3) -> str:
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }
    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }
    for attempt in range(retries):
        try:
            response = httpx.post(GEMINI_URL, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
            else:
                raise e


def classify_transactions(df: pd.DataFrame) -> pd.DataFrame:
    df["llm_category"] = None
    df["llm_failed"] = False

    uncategorised_mask = df["category"] == "Uncategorised"
    uncategorised = df[uncategorised_mask].copy()

    if uncategorised.empty:
        return df

    rows_text = ""
    for idx, row in uncategorised.iterrows():
        rows_text += f"- Index {idx}: merchant={row['merchant']}, amount={row['amount']}, currency={row['currency']}\n"

    prompt = f"""You are a financial transaction classifier.
Classify each transaction into exactly one of these categories:
Food, Shopping, Travel, Transport, Utilities, Cash Withdrawal, Entertainment, Other

Transactions:
{rows_text}

Respond ONLY with a JSON object like this:
{{"results": [{{"index": 0, "category": "Food"}}, ...]}}

Use the exact index numbers provided. No explanation, just JSON."""

    try:
        response_text = call_gemini(prompt)
        response_text = response_text.strip()
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
        response_text = response_text.strip()

        result = json.loads(response_text)
        for item in result.get("results", []):
            idx = item["index"]
            category = item["category"]
            if category in VALID_CATEGORIES:
                df.at[idx, "llm_category"] = category
                df.at[idx, "category"] = category

    except Exception:
        df.loc[uncategorised_mask, "llm_failed"] = True

    return df


def generate_narrative(df: pd.DataFrame) -> dict:
    inr_df = df[df["currency"] == "INR"]
    usd_df = df[df["currency"] == "USD"]

    total_spend_inr = float(inr_df["amount"].sum()) if not inr_df.empty else 0.0
    total_spend_usd = float(usd_df["amount"].sum()) if not usd_df.empty else 0.0
    anomaly_count = int(df["is_anomaly"].sum())

    top_merchants = (
        df.groupby("merchant")["amount"]
        .sum()
        .sort_values(ascending=False)
        .head(3)
        .reset_index()
        .rename(columns={"amount": "total_spent"})
        .to_dict(orient="records")
    )

    top_names = [m["merchant"] for m in top_merchants]
    risk_level = "high" if anomaly_count > 5 else "medium" if anomaly_count > 2 else "low"

    narrative = (
        f"Total spending recorded is ₹{total_spend_inr:,.2f} INR and ${total_spend_usd:,.2f} USD. "
        f"Top merchants by spend are {', '.join(top_names)}. "
        f"{anomaly_count} anomalous transactions were detected, indicating a {risk_level} risk level."
    )

    return {
        "total_spend_inr": total_spend_inr,
        "total_spend_usd": total_spend_usd,
        "top_merchants": top_merchants,
        "anomaly_count": anomaly_count,
        "narrative": narrative,
        "risk_level": risk_level,
    }