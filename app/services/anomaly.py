import pandas as pd

DOMESTIC_ONLY_MERCHANTS = [
    "swiggy", "ola", "irctc", "zomato", "bigbasket",
    "jio recharge", "blinkit", "dunzo"
]


def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    df["is_anomaly"] = False
    df["anomaly_reason"] = None

    # 1. Flag amounts exceeding 3x the account's median
    for account_id, group in df.groupby("account_id"):
        median_amount = group["amount"].median()
        threshold = median_amount * 3

        outlier_mask = (df["account_id"] == account_id) & (df["amount"] > threshold)
        df.loc[outlier_mask, "is_anomaly"] = True
        df.loc[outlier_mask, "anomaly_reason"] = df.loc[outlier_mask, "anomaly_reason"].apply(
            lambda x: f"Amount exceeds 3x account median ({median_amount:.2f})" if x is None
            else x + f"; Amount exceeds 3x account median ({median_amount:.2f})"
        )

    # 2. Flag USD transactions on domestic-only merchants
    def is_domestic_only(merchant):
        if pd.isna(merchant):
            return False
        return any(d in str(merchant).lower() for d in DOMESTIC_ONLY_MERCHANTS)

    usd_domestic_mask = (df["currency"] == "USD") & (df["merchant"].apply(is_domestic_only))
    df.loc[usd_domestic_mask, "is_anomaly"] = True
    df.loc[usd_domestic_mask, "anomaly_reason"] = df.loc[usd_domestic_mask, "anomaly_reason"].apply(
        lambda x: "USD transaction on domestic-only merchant" if x is None
        else x + "; USD transaction on domestic-only merchant"
    )

    return df