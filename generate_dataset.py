import os, random
from datetime import datetime, timedelta
import pandas as pd

def generate_demo_dataset(output_path: str = "data/data_assets.csv", num_records: int = 110) -> pd.DataFrame:
    random.seed(42)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    ref = datetime(2026, 12, 22)
    depts = {
        "Marketing": ["Ananya Sharma", "Rohan Verma", "Priya Nair"],
        "Human Resources": ["Karthik Reddy", "Meera Iyer"],
        "Finance": ["Suresh Patel", "Divya Menon"],
        "IT & Security": ["Vikram Rao", "Neha Kulkarni"],
        "Customer Support": ["Arjun Das", "Sneha Joshi"],
        "Sales": ["Rahul Kapoor", "Pooja Bhat"],
        "Legal & Compliance": ["Amit Deshmukh"],
        "Product & Analytics": ["Siddharth Jain", "Kavita Sinha"],
    }
    templates = [
        ("Customer Profile Database", "Customer Data", "CRM Portal", "Service Delivery"),
        ("Employee Payroll Records", "Employee Data", "HRMS System", "Payroll & Statutory Compliance"),
        ("E-Commerce Transaction Log", "Financial Data", "Payment Gateway", "Order Fulfilment & Billing"),
        ("Website Clickstream Analytics", "Behavioural Data", "Web Analytics SDK", "Product Analytics"),
        ("Newsletter Subscriber List", "Marketing Data", "Website Signup Form", "Marketing Communications"),
        ("Support Ticket Transcripts", "Customer Support Data", "Helpdesk Platform", "Customer Support"),
    ]
    statuses = ["Valid", "Valid", "Valid", "Missing", "Expired", "Withdrawn", "Pending"]
    sharing_cats = ["No Sharing", "Internal Sharing", "External Sharing", "Third-Party Sharing", "Restricted Sharing"]
    vendors = ["CloudMail Communications", "FinPay Gateway Pvt Ltd", "InsightTrack Analytics", "SecureHR Cloud"]
    rows = []
    for i in range(1, num_records + 1):
        dept = random.choice(list(depts.keys()))
        owner = "" if i in {12, 34, 57, 89} else random.choice(depts[dept])
        base, cat, src, purpose = random.choice(templates)
        if i in {25, 68}:
            purpose = ""
        c_status = random.choice(statuses)
        coll = ref - timedelta(days=random.randint(60, 900))
        c_date = (coll + timedelta(days=5)).strftime("%Y-%m-%d") if c_status in ("Valid", "Expired", "Withdrawn") else ""
        exp_date = (ref + timedelta(days=15 if i % 11 == 0 else 200)).strftime("%Y-%m-%d") if c_status == "Valid" else ((ref - timedelta(days=45)).strftime("%Y-%m-%d") if c_status in ("Expired", "Withdrawn") else "")
        sharing = random.choice(sharing_cats)
        recipient = "" if (sharing in ("External Sharing", "Third-Party Sharing") and i in {18, 41, 73, 95}) else (random.choice(vendors) if sharing in ("External Sharing", "Third-Party Sharing") else ("Internal" if sharing == "Internal Sharing" else "None"))
        rows.append({
            "Record ID": f"DA-{i:04d}", "Data Asset Name": f"{base} ({i})", "Data Category": cat,
            "Data Owner": owner, "Department": dept, "Data Source": src,
            "Collection Date": coll.strftime("%Y-%m-%d"), "Consent Status": c_status,
            "Consent Date": c_date, "Consent Expiry Date": exp_date, "Processing Purpose": purpose,
            "Data Sharing Category": sharing, "Third-Party Recipient": recipient,
            "Retention Period": "3 Years", "Data Sensitivity Level": "High" if cat in ("Financial Data", "Employee Data") else "Medium",
            "Last Reviewed Date": (ref - timedelta(days=30)).strftime("%Y-%m-%d"), "Record Status": "Active",
        })
    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    print(f"Generated {len(df)} records at {output_path}")
    return df

if __name__ == "__main__":
    generate_demo_dataset()
