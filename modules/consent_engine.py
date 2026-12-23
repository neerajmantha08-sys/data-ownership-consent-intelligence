from datetime import datetime
import pandas as pd

EXPIRY_WARNING_DAYS = 30

def enrich_consent_risk(df: pd.DataFrame, reference_date: datetime | None = None) -> pd.DataFrame:
    ref = reference_date or datetime.now()
    out = df.copy()
    risks, flags, reasons, days_list = [], [], [], []
    for _, row in out.iterrows():
        status = str(row.get("Consent Status", "")).strip()
        c_date = str(row.get("Consent Date", "")).strip()
        exp_str = str(row.get("Consent Expiry Date", "")).strip()
        owner = str(row.get("Data Owner", "")).strip()
        purpose = str(row.get("Processing Purpose", "")).strip()
        sharing = str(row.get("Data Sharing Category", "")).strip()
        rec = str(row.get("Third-Party Recipient", "")).strip()

        days_left = None
        if exp_str:
            try:
                days_left = (datetime.strptime(exp_str, "%Y-%m-%d") - ref).days
            except ValueError:
                days_left = None
        days_list.append(days_left)

        r_list, risk = [], "Low Risk"
        if status in ("Missing", "Expired", "Withdrawn"):
            risk = "High Risk"
            r_list.append(f"Consent is {status} (review lawful basis)")
        elif status == "Pending":
            risk = "Medium Risk"
            r_list.append("Consent pending")
        elif status == "Valid":
            if days_left is not None and days_left < 0:
                risk = "High Risk"
                r_list.append("Marked Valid but expired")
            elif days_left is not None and days_left <= EXPIRY_WARNING_DAYS:
                risk = "Medium Risk"
                r_list.append(f"Expires in {days_left} days")
            elif not c_date:
                risk = "Medium Risk"
                r_list.append("Missing Consent Date")
        if not owner:
            risk = "Medium Risk" if risk == "Low Risk" else risk
            r_list.append("Missing Data Owner")
        if not purpose:
            risk = "Medium Risk" if risk == "Low Risk" else risk
            r_list.append("Missing Processing Purpose")
        if sharing in ("External Sharing", "Third-Party Sharing") and rec in ("", "None", "N/A"):
            risk = "High Risk"
            r_list.append("Missing Third-Party Recipient")

        needs_review = "Yes" if (risk in ("Medium Risk", "High Risk") or row.get("Record Status") == "Under Review") else "No"
        risks.append(risk); flags.append(needs_review); reasons.append("; ".join(r_list) if r_list else "OK")

    out["Consent Risk Level"] = risks
    out["Days to Expiry"] = days_list
    out["Requires Review"] = flags
    out["Risk Reason"] = reasons
    return out

def get_expiring_consent(df: pd.DataFrame, warning_days: int = EXPIRY_WARNING_DAYS) -> pd.DataFrame:
    if df.empty or "Days to Expiry" not in df.columns:
        return df.iloc[0:0]
    m = (df["Consent Status"] == "Valid") & df["Days to Expiry"].notna() & (df["Days to Expiry"] >= 0) & (df["Days to Expiry"] <= warning_days)
    return df.loc[m].sort_values(by="Days to Expiry")
