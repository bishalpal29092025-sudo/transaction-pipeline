import pandas as pd
import re
from io import StringIO


def clean_csv(csv_content: str):
    df = pd.read_csv(StringIO(csv_content))
    raw_df = df.copy()

    # Strip whitespace from all string columns
    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)

    # 1. Normalize date formats to ISO 8601 (YYYY-MM-DD)
    def normalize_date(date_str):
        if pd.isna(date_str):
            return None
        date_str = str(date_str).strip()
        # DD-MM-YYYY
        if re.match(r"^\d{2}-\d{2}-\d{4}$", date_str):
            try:
                return pd.to_datetime(date_str, format="%d-%m-%Y").strftime("%Y-%m-%d")
            except:
                return None
        # YYYY/MM/DD
        if re.match(r"^\d{4}/\d{2}/\d{2}$", date_str):
            try:
                return pd.to_datetime(date_str, format="%Y/%m/%d").strftime("%Y-%m-%d")
            except:
                return None
        # Already ISO
        if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
            return date_str
        return None

    df["date"] = df["date"].apply(normalize_date)

    # 2. Strip currency symbols from amount
    def clean_amount(val):
        if pd.isna(val):
            return None
        val = str(val).replace("$", "").replace(",", "").strip()
        try:
            return float(val)
        except:
            return None

    df["amount"] = df["amount"].apply(clean_amount)

    # 3. Uppercase currency and status
    df["currency"] = df["currency"].apply(
        lambda x: str(x).upper().strip() if pd.notna(x) else x
    )
    df["status"] = df["status"].apply(
        lambda x: str(x).upper().strip() if pd.notna(x) else x
    )

    # 4. Fill missing categories
    df["category"] = df["category"].apply(
        lambda x: x if (pd.notna(x) and str(x).strip() != "") else "Uncategorised"
    )

    # 5. Fill missing txn_id with generated value
    df["txn_id"] = df["txn_id"].apply(
        lambda x: x if (pd.notna(x) and str(x).strip() != "") else None
    )

    # 6. Remove exact duplicate rows
    df = df.drop_duplicates()

    # Reset index
    df = df.reset_index(drop=True)

    return raw_df, df