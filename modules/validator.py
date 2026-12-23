from datetime import datetime
import pandas as pd
from modules.data_manager import VALID_CONSENT_STATUSES, VALID_SHARING_CATEGORIES

MANDATORY_FIELDS = [
    "Record ID", "Data Asset Name", "Data Category", "Data Owner", "Department",
    "Collection Date", "Consent Status", "Processing Purpose", "Data Sharing Category",
]
DATE_FIELDS = ["Collection Date", "Consent Date", "Consent Expiry Date", "Last Reviewed Date"]

def _valid_date(val: str) -> bool:
    if not val or not str(val).strip():
        return True
    try:
        datetime.strptime(str(val).strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False

def run_validation(df: pd.DataFrame, reference_date: datetime | None = None) -> tuple[pd.DataFrame, dict]:
    ref = reference_date or datetime.now()
    issues = []
    if df.empty:
        return pd.DataFrame(columns=["Record ID", "Issue Type", "Severity", "Field", "Description"]), {
            "total_records": 0, "total_issues": 0, "records_with_issues": 0,
            "duplicate_ids": 0, "missing_owners": 0, "missing_purposes": 0,
            "invalid_dates": 0, "missing_recipients": 0,
        }
    dup_mask = df["Record ID"].duplicated(keep=False) & (df["Record ID"].str.strip() != "")
    dup_ids = df.loc[dup_mask, "Record ID"].unique().tolist()
    for rid in dup_ids:
        issues.append({"Record ID": rid, "Issue Type": "Duplicate Record ID", "Severity": "High", "Field": "Record ID", "Description": f"Duplicate ID '{rid}'."})

    for _, row in df.iterrows():
        rid = row.get("Record ID", "UNKNOWN") or "UNKNOWN"
        for field in MANDATORY_FIELDS:
            if not str(row.get(field, "")).strip():
                sev = "High" if field in ("Record ID", "Data Owner", "Processing Purpose", "Consent Status") else "Medium"
                issues.append({"Record ID": rid, "Issue Type": "Missing Mandatory Field", "Severity": sev, "Field": field, "Description": f"Blank '{field}'."})
        for dfield in DATE_FIELDS:
            val = str(row.get(dfield, "")).strip()
            if val and not _valid_date(val):
                issues.append({"Record ID": rid, "Issue Type": "Invalid Date Format", "Severity": "Medium", "Field": dfield, "Description": f"Invalid date '{val}'."})
        c_status = str(row.get("Consent Status", "")).strip()
        if c_status and c_status not in VALID_CONSENT_STATUSES:
            issues.append({"Record ID": rid, "Issue Type": "Invalid Consent Status", "Severity": "High", "Field": "Consent Status", "Description": f"Unknown status '{c_status}'."})
        exp_str = str(row.get("Consent Expiry Date", "")).strip()
        if c_status == "Valid" and exp_str and _valid_date(exp_str) and datetime.strptime(exp_str, "%Y-%m-%d") < ref:
            issues.append({"Record ID": rid, "Issue Type": "Expired Consent Marked Valid", "Severity": "High", "Field": "Consent Expiry Date", "Description": f"Expiry {exp_str} passed."})
        sharing = str(row.get("Data Sharing Category", "")).strip()
        rec = str(row.get("Third-Party Recipient", "")).strip()
        if sharing in ("External Sharing", "Third-Party Sharing") and rec in ("", "None", "N/A"):
            issues.append({"Record ID": rid, "Issue Type": "Missing Third-Party Recipient", "Severity": "High", "Field": "Third-Party Recipient", "Description": "Missing recipient for external/third-party sharing."})
        if sharing and sharing not in VALID_SHARING_CATEGORIES:
            issues.append({"Record ID": rid, "Issue Type": "Invalid Sharing Category", "Severity": "Medium", "Field": "Data Sharing Category", "Description": f"Unknown sharing '{sharing}'."})

    issues_df = pd.DataFrame(issues) if issues else pd.DataFrame(columns=["Record ID", "Issue Type", "Severity", "Field", "Description"])
    summary = {
        "total_records": len(df),
        "total_issues": len(issues_df),
        "records_with_issues": int(issues_df["Record ID"].nunique()) if not issues_df.empty else 0,
        "duplicate_ids": len(dup_ids),
        "missing_owners": int((df["Data Owner"].astype(str).str.strip() == "").sum()),
        "missing_purposes": int((df["Processing Purpose"].astype(str).str.strip() == "").sum()),
        "invalid_dates": int((issues_df["Issue Type"] == "Invalid Date Format").sum()) if not issues_df.empty else 0,
        "missing_recipients": int((issues_df["Issue Type"] == "Missing Third-Party Recipient").sum()) if not issues_df.empty else 0,
    }
    return issues_df, summary
