import streamlit as st
import pandas as pd
import plotly.express as px
from modules.data_manager import (
    load_data, add_record, update_record,
    VALID_CONSENT_STATUSES, VALID_SHARING_CATEGORIES,
    VALID_SENSITIVITY_LEVELS, VALID_RECORD_STATUSES,
)
from modules.validator import run_validation
from modules.consent_engine import enrich_consent_risk, get_expiring_consent
from modules.analytics import compute_kpis, group_counts, get_sharing_summary
from modules.reporting import (
    df_to_pdf_bytes, build_governance_issue_report, build_consent_monitoring_report,
)

NAV_ITEMS = [
    ("Home", "Home"),
    ("Dashboard", "Dashboard"),
    ("Assets & CRUD", "Assets"),
    ("Consent Monitor", "Consent"),
    ("Ownership & Sharing", "Ownership"),
    ("Validation & Exports", "Reports"),
    ("Privacy Docs", "Docs"),
]

st.set_page_config(
    page_title="Data Ownership & Consent Management Intelligence System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        .stApp { background: #F4F2EC !important; }
        [data-testid="stHeader"], header[data-testid="stHeader"], .stAppHeader,
        [data-testid="stToolbar"], [data-testid="stDecoration"],
        [data-testid="stStatusWidget"], [data-testid="stDeployButton"],
        .stDeployButton, #MainMenu, footer {
            display: none !important;
            visibility: hidden !important;
            height: 0 !important;
        }
        [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
        .block-container {
            max-width: 1280px !important;
            padding-top: 28px !important;
            padding-bottom: 48px !important;
        }
        .top-nav-shell {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            background: #FFFFFF;
            border: 1px solid #E6E2D8;
            border-radius: 16px;
            padding: 12px 18px;
            margin-bottom: 18px;
            overflow: visible;
        }
        .brand-wrap {
            display: flex;
            align-items: center;
            gap: 12px;
            flex-shrink: 0;
        }
        .brand-mark {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: #E4EFE9;
            color: #1F6F54;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 18px;
        }
        .brand-title {
            font-weight: 700;
            font-size: 1.05rem;
            color: #18201C;
            line-height: 1.3;
            white-space: nowrap;
        }
        .brand-sub {
            font-size: 0.78rem;
            color: #5C6660;
            line-height: 1.25;
            white-space: nowrap;
        }
        div[data-testid="stRadio"] > div {
            gap: 8px !important;
            flex-wrap: wrap !important;
            justify-content: flex-end;
            align-items: center;
        }
        div[data-testid="stRadio"] label {
            background: #DCF26A !important;
            color: #18201C !important;
            border-radius: 10px !important;
            padding: 8px 14px !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            line-height: 1.2 !important;
            margin: 0 !important;
            cursor: pointer;
            border: 1px solid #C9E252 !important;
        }
        div[data-testid="stRadio"] label:has(input:checked) {
            background: #1F6F54 !important;
            color: #FFFFFF !important;
            border-color: #1F6F54 !important;
        }
        div[data-testid="stRadio"] label > div:first-child { display: none !important; }
        .hero-card {
            background: #FFFFFF;
            border: 1px solid #E6E2D8;
            border-radius: 22px;
            padding: 40px 44px;
            margin-top: 8px;
            margin-bottom: 22px;
        }
        .pill-badge {
            display: inline-block;
            background: #DCF26A;
            color: #18201C;
            font-size: 0.84rem;
            font-weight: 600;
            padding: 6px 14px;
            border-radius: 999px;
            margin-bottom: 16px;
        }
        .hero-title {
            font-size: 3rem;
            font-weight: 800;
            color: #111815;
            line-height: 1.12;
            letter-spacing: -0.03em;
            max-width: 820px;
            margin: 0 0 14px 0;
        }
        .hero-copy {
            font-size: 1.08rem;
            color: #4E5852;
            line-height: 1.6;
            max-width: 740px;
            margin: 0;
        }
        .feat-card {
            background: #FFFFFF;
            border: 1px solid #E6E2D8;
            border-radius: 18px;
            padding: 24px;
            height: 100%;
        }
        .feat-icon {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: #EAF3EE;
            color: #1F6F54;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            margin-bottom: 14px;
        }
        .feat-title { font-size: 1.12rem; font-weight: 700; color: #18201C; margin-bottom: 8px; }
        .feat-copy { font-size: 0.93rem; color: #5C6660; line-height: 1.5; }
        div.stButton > button {
            min-height: 44px !important;
            height: auto !important;
            white-space: nowrap !important;
            padding: 0.5rem 1rem !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
        }
        div.stButton > button[kind="primary"] {
            background: #1F6F54 !important;
            color: #FFFFFF !important;
            border: none !important;
        }
        div.stButton > button[kind="secondary"] {
            background: #DCF26A !important;
            color: #18201C !important;
            border: none !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def parse_search_terms(raw_query: str) -> list[str]:
    cleaned = raw_query.replace(";", ",").replace("\n", ",")
    parts = []
    for chunk in cleaned.split(","):
        for token in chunk.strip().split():
            t = token.strip().lower()
            if t:
                parts.append(t)
    return list(dict.fromkeys(parts))


def filter_dataframe(df: pd.DataFrame, terms: list[str], risk_sel: list[str], dept_sel: list[str], status_sel: list[str]) -> pd.DataFrame:
    out = df.copy()
    if terms:
        cols = ["Record ID", "Data Asset Name", "Data Owner", "Department", "Data Category"]
        mask = pd.Series(False, index=out.index)
        for t in terms:
            t_mask = out[cols].astype(str).apply(lambda c: c.str.lower().str.contains(t, regex=False, na=False)).any(axis=1)
            mask = mask | t_mask
        out = out[mask]
    if risk_sel:
        out = out[out["Consent Risk Level"].isin(risk_sel)]
    if dept_sel:
        out = out[out["Department"].isin(dept_sel)]
    if status_sel:
        out = out[out["Consent Status"].isin(status_sel)]
    return out


def main():
    if "active_page" not in st.session_state:
        st.session_state.active_page = "Home"

    raw_df = load_data()
    enriched_df = enrich_consent_risk(raw_df)
    issues_df, val_summary = run_validation(raw_df)

    nav_cols = st.columns([2.3, 1, 1.15, 1.05, 1.05, 1.15, 0.95])
    with nav_cols[0]:
        st.markdown(
            '<div class="brand-wrap"><div class="brand-mark">🛡️</div>'
            '<div><div class="brand-title">Consent Intelligence</div>'
            '<div class="brand-sub">Data Ownership &amp; Governance</div></div></div>',
            unsafe_allow_html=True,
        )
    for col, (page_key, short_label) in zip(nav_cols[1:], NAV_ITEMS):
        with col:
            is_active = st.session_state.active_page == page_key
            if st.button(short_label, key=f"nav_{page_key}", type="primary" if is_active else "secondary", use_container_width=True):
                st.session_state.active_page = page_key
                st.rerun()

    page = st.session_state.active_page

    filtered = enriched_df.copy()
    terms, risk_sel, dept_sel, status_sel = [], [], [], []
    if page != "Home":
        f1, f2, f3, f4 = st.columns([2.2, 1.1, 1.1, 1.2])
        raw_q = f1.text_input(
            "Search (comma/space separated IDs, Assets, Owners, Depts)",
            placeholder="e.g., 0073, 0046 or DA-0012 DA-0025",
        )
        risk_sel = f2.multiselect("Risk Level", ["High Risk", "Medium Risk", "Low Risk"])
        dept_sel = f3.multiselect("Department", sorted(enriched_df["Department"].unique().tolist()))
        status_sel = f4.multiselect("Consent Status", sorted(enriched_df["Consent Status"].unique().tolist()))
        terms = parse_search_terms(raw_q)
        filtered = filter_dataframe(enriched_df, terms, risk_sel, dept_sel, status_sel)
        if terms:
            st.caption(f"Matched {len(filtered)} of {len(enriched_df)} records for terms: {', '.join(terms)}")

    if page == "Home":
        st.markdown(
            """
            <div class="hero-card">
                <div class="pill-badge">✦ Smart Data Governance System</div>
                <div class="hero-title">Data Ownership &amp; Consent Intelligence</div>
                <div class="hero-copy">
                    Turn data asset inventories, ownership records, consent expiries, and third-party sharing
                    logs into clear governance risks, live validation checks, and exportable audit reports.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        cta1, cta2, _ = st.columns([1.4, 1.1, 3.5])
        with cta1:
            if st.button("Open Governance Dashboard →", type="primary", use_container_width=True):
                st.session_state.active_page = "Dashboard"
                st.rerun()
        with cta2:
            if st.button("▶ Manage Records", type="secondary", use_container_width=True):
                st.session_state.active_page = "Assets & CRUD"
                st.rerun()

        st.markdown("<br>", unsafe_allow_html=True)
        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            st.markdown(
                '<div class="feat-card"><div class="feat-icon">📊</div>'
                '<div class="feat-title">Ownership Insights</div>'
                '<div class="feat-copy">Track asset counts by department and data owner, surface unassigned records, and inspect processing purposes.</div></div>',
                unsafe_allow_html=True,
            )
        with fc2:
            st.markdown(
                '<div class="feat-card"><div class="feat-icon">⚠️</div>'
                '<div class="feat-title">Consent Risk Detection</div>'
                '<div class="feat-copy">Flag missing, expired, withdrawn, or soon-to-expire consent while keeping alternative lawful grounds clear.</div></div>',
                unsafe_allow_html=True,
            )
        with fc3:
            st.markdown(
                '<div class="feat-card"><div class="feat-icon">✓</div>'
                '<div class="feat-title">Validation &amp; Exports</div>'
                '<div class="feat-copy">Run dynamic Pandas checks for missing recipients or invalid dates and download live PDF table reports.</div></div>',
                unsafe_allow_html=True,
            )

    elif page == "Dashboard":
        k = compute_kpis(filtered)
        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Assets", k["total_assets"])
        c2.metric("Valid", k["valid_consent"])
        c3.metric("Missing", k["missing_consent"])
        c4.metric("Expired", k["expired_consent"])
        c5.metric("Withdrawn", k["withdrawn_consent"])
        c6.metric("Review", k["requires_review"])

        if filtered.empty:
            st.warning("No records matched your search/filters.")
            return

        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(group_counts(filtered, "Consent Status"), names="Consent Status", values="Count", hole=0.45, title="Consent Status")
            fig.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
            st.plotly_chart(fig, use_container_width=True)
        with col2:
            fig = px.bar(group_counts(filtered, "Consent Risk Level"), x="Consent Risk Level", y="Count", title="Risk Levels")
            fig.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Side-by-Side Record Comparison")
        comp_cols = [
            "Record ID", "Data Asset Name", "Department", "Data Owner",
            "Consent Status", "Consent Risk Level", "Consent Expiry Date",
            "Data Sharing Category", "Third-Party Recipient", "Risk Reason",
        ]
        st.dataframe(filtered[[c for c in comp_cols if c in filtered.columns]], use_container_width=True)

        st.subheader("Prioritised Governance Issues")
        st.dataframe(build_governance_issue_report(filtered), use_container_width=True)

    elif page == "Assets & CRUD":
        t1, t2, t3 = st.tabs(["Add Record", "Edit Record", "Records"])
        with t1:
            with st.form("add_form"):
                rid = st.text_input("Record ID", placeholder="DA-0111")
                name = st.text_input("Data Asset Name")
                owner = st.text_input("Data Owner")
                dept = st.text_input("Department", value="Marketing")
                purpose = st.text_input("Processing Purpose", value="Customer Support")
                c_status = st.selectbox("Consent Status", VALID_CONSENT_STATUSES)
                sharing = st.selectbox("Sharing", VALID_SHARING_CATEGORIES)
                if st.form_submit_button("Add"):
                    ok, msg, _ = add_record(raw_df, {
                        "Record ID": rid, "Data Asset Name": name, "Data Category": "Customer Data",
                        "Data Owner": owner, "Department": dept, "Data Source": "Portal",
                        "Collection Date": "2026-12-23", "Consent Status": c_status,
                        "Consent Date": "", "Consent Expiry Date": "", "Processing Purpose": purpose,
                        "Data Sharing Category": sharing, "Third-Party Recipient": "None",
                        "Retention Period": "3 Years", "Data Sensitivity Level": "Medium",
                        "Last Reviewed Date": "2026-12-23", "Record Status": "Active",
                    })
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()
        with t2:
            sel = st.selectbox("Record ID", raw_df["Record ID"].tolist())
            rec = raw_df[raw_df["Record ID"] == sel].iloc[0]
            with st.form("edit_form"):
                owner = st.text_input("Data Owner", value=rec["Data Owner"])
                c_status = st.selectbox(
                    "Consent Status", VALID_CONSENT_STATUSES,
                    index=VALID_CONSENT_STATUSES.index(rec["Consent Status"]) if rec["Consent Status"] in VALID_CONSENT_STATUSES else 0,
                )
                if st.form_submit_button("Save"):
                    ok, msg, _ = update_record(raw_df, sel, {"Data Owner": owner, "Consent Status": c_status})
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()
        with t3:
            st.dataframe(filtered, use_container_width=True)

    elif page == "Consent Monitor":
        st.subheader("Expiring Within 30 Days")
        st.dataframe(get_expiring_consent(filtered), use_container_width=True)
        st.subheader("High Risk Records")
        st.dataframe(build_consent_monitoring_report(filtered[filtered["Consent Risk Level"] == "High Risk"]), use_container_width=True)

    elif page == "Ownership & Sharing":
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(px.bar(group_counts(filtered, "Department"), x="Department", y="Count", title="Assets by Department"), use_container_width=True)
            st.plotly_chart(px.bar(group_counts(filtered, "Data Owner"), x="Data Owner", y="Count", title="Assets by Owner"), use_container_width=True)
        with c2:
            s = get_sharing_summary(filtered)
            st.dataframe(pd.DataFrame([s]), use_container_width=True, hide_index=True)
            st.plotly_chart(px.pie(group_counts(filtered, "Data Sharing Category"), names="Data Sharing Category", values="Count", title="Sharing Categories"), use_container_width=True)

    elif page == "Validation & Exports":
        matched_ids = set(filtered["Record ID"].astype(str))
        filtered_issues = issues_df[issues_df["Record ID"].astype(str).isin(matched_ids)] if (terms or risk_sel or dept_sel or status_sel) else issues_df
        summary_table = pd.DataFrame([{
            "Total Dataset Records": val_summary["total_records"],
            "Filtered Records": len(filtered),
            "Total Issues (Dataset)": val_summary["total_issues"],
            "Filtered Issues": len(filtered_issues),
            "Missing Owners": val_summary["missing_owners"],
            "Missing Purposes": val_summary["missing_purposes"],
            "Missing Recipients": val_summary["missing_recipients"],
        }])
        st.dataframe(summary_table, use_container_width=True, hide_index=True)
        st.dataframe(filtered_issues, use_container_width=True)
        d1, d2, d3 = st.columns(3)
        d1.download_button("Filtered PDF", df_to_pdf_bytes(filtered, "Filtered Data Assets Report"), "filtered_report.pdf", "application/pdf", use_container_width=True)
        d2.download_button("Validation PDF", df_to_pdf_bytes(filtered_issues, "Validation Issues Report"), "validation_report.pdf", "application/pdf", use_container_width=True)
        d3.download_button("Governance Issues PDF", df_to_pdf_bytes(build_governance_issue_report(filtered), "Governance Issues Report"), "governance_issues_report.pdf", "application/pdf", use_container_width=True)

    elif page == "Privacy Docs":
        st.warning("Educational demo only — not a legally certified GDPR/DPDP compliance tool.")
        st.markdown("Proposed controls: RBAC, SSO/OAuth, TLS/AES-256 encryption, immutable audit logs.")


if __name__ == "__main__":
    main()

