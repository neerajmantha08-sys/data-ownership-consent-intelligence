import os
import pandas as pd
from generate_dataset import generate_demo_dataset

DATA_PATH = "data/data_assets.csv"
EXPECTED_COLUMNS = [
    "Record ID", "Data Asset Name", "Data Category", "Data Owner", "Department",
    "Data Source", "Collection Date", "Consent Status", "Consent Date",
    "Consent Expiry Date", "Processing Purpose", "Data Sharing Category",
    "Third-Party Recipient", "Retention Period", "Data Sensitivity Level",
    "Last Reviewed Date", "Record Status",
]
VALID_CONSENT_STATUSES = ["Valid", "Missing", "Expired", "Withdrawn", "Pending"]
VALID_SHARING_CATEGORIES = ["No Sharing", "Internal Sharing", "External Sharing", "Third-Party Sharing", "Restricted Sharing"]
VALID_SENSITIVITY_LEVELS = ["Low", "Medium", "High", "Critical"]
VALID_RECORD_STATUSES = ["Active", "Under Review", "Archived"]

def load_data(path: str = DATA_PATH) -> pd.DataFrame:
    if not os.path.exists(path):
        df = generate_demo_dataset(path)
    else:
        df = pd.read_csv(path, dtype=str).fillna("")
    for col in EXPECTED_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df[EXPECTED_COLUMNS].copy()

def save_data(df: pd.DataFrame, path: str = DATA_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df[EXPECTED_COLUMNS].to_csv(path, index=False)

def add_record(df: pd.DataFrame, new_record: dict) -> tuple[bool, str, pd.DataFrame]:
    rid = str(new_record.get("Record ID", "")).strip()
    if not rid:
        return False, "Record ID is mandatory.", df
    if rid in df["Record ID"].astype(str).str.strip().values:
        return False, f"Duplicate Record ID '{rid}' already exists.", df
    row = {col: str(new_record.get(col, "")).strip() for col in EXPECTED_COLUMNS}
    updated = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    save_data(updated)
    return True, f"Record '{rid}' added successfully.", updated

def update_record(df: pd.DataFrame, record_id: str, updated_fields: dict) -> tuple[bool, str, pd.DataFrame]:
    mask = df["Record ID"].astype(str).str.strip() == str(record_id).strip()
    if not mask.any():
        return False, f"Record ID '{record_id}' not found.", df
    updated = df.copy()
    for col in EXPECTED_COLUMNS:
        if col in updated_fields and col != "Record ID":
            updated.loc[mask, col] = str(updated_fields[col]).strip()
    save_data(updated)
    return True, f"Record '{record_id}' updated successfully.", updated
