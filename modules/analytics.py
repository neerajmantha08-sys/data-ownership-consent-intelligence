import pandas as pd

def compute_kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total_assets": 0, "valid_consent": 0, "missing_consent": 0, "expired_consent": 0, "withdrawn_consent": 0, "requires_review": 0}
    return {
        "total_assets": len(df),
        "valid_consent": int((df["Consent Status"] == "Valid").sum()),
        "missing_consent": int((df["Consent Status"] == "Missing").sum()),
        "expired_consent": int((df["Consent Status"] == "Expired").sum()),
        "withdrawn_consent": int((df["Consent Status"] == "Withdrawn").sum()),
        "requires_review": int((df["Requires Review"] == "Yes").sum()) if "Requires Review" in df.columns else 0,
    }

def group_counts(df: pd.DataFrame, column: str, empty_label: str = "Unassigned") -> pd.DataFrame:
    if df.empty or column not in df.columns:
        return pd.DataFrame({column: [], "Count": []})
    s = df[column].astype(str).str.strip().replace("", empty_label).value_counts().reset_index()
    s.columns = [column, "Count"]
    return s

def get_sharing_summary(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total_shared": 0, "external_or_third_party": 0, "missing_recipients": 0}
    ext = df["Data Sharing Category"].isin(["External Sharing", "Third-Party Sharing"])
    miss = ext & df["Third-Party Recipient"].astype(str).str.strip().isin(["", "None", "N/A"])
    return {"total_shared": int((df["Data Sharing Category"] != "No Sharing").sum()), "external_or_third_party": int(ext.sum()), "missing_recipients": int(miss.sum())}
