"""
Interactive Streamlit Dashboard for Scholarship Intelligence Engine & Crawler.
Features:
- Real-time KPI summaries & distribution charts
- Searchable & filterable scholarship directory
- Deep-dive scholarship inspection with algorithmic confidence breakdown ('Why this score?')
- Ground-truth verbatim source evidence inspector
- Change history audit trails & Run 1 vs Run 2 simulation triggers
- One-click JSON / CSV export
"""
import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from database.db_manager import DatabaseManager
from database.models import Scholarship
from crawler.runner import CrawlerOrchestrator

# Set Page Config
st.set_page_config(
    page_title="Scholarship Intelligence Engine | Atlas Prototype",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Database & Orchestrator
@st.cache_resource
def get_db_and_orchestrator():
    db = DatabaseManager()
    # Auto seed if database is empty
    if db.get_metrics()["total_discovered"] == 0:
        orch = CrawlerOrchestrator(db)
        orch.simulate_multirun_changes()
    else:
        orch = CrawlerOrchestrator(db)
    return db, orch

db, orchestrator = get_db_and_orchestrator()

# Header & Branding
st.markdown("""
<div style="background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%); padding: 24px; border-radius: 12px; color: white; margin-bottom: 24px;">
    <h1 style="margin: 0; font-size: 28px; font-weight: 700;">🎓 Scholarship Intelligence & Verification Engine</h1>
    <p style="margin: 6px 0 0 0; opacity: 0.9; font-size: 15px;">
        Automated Crawler, Primary-Source Authenticator & Real-Time Change Detection System for Indian Student Funding
    </p>
</div>
""", unsafe_allow_html=True)

# Fetch Current Metrics
metrics = db.get_metrics()

# Top KPI Metric Cards
kpi1, kpi2, kpi3, kpi4, kpi5, kpi6, kpi7 = st.columns(7)
kpi1.metric("Discovered", metrics["total_discovered"], help="Total unique scholarships discovered across portals")
kpi2.metric("Verified (≥95%)", metrics["verified_95_plus"], delta=f"{round(metrics['verified_95_plus']/max(1, metrics['total_discovered'])*100)}%", help="Scholarships backed by verified official source evidence")
kpi3.metric("Review Req.", metrics["review_required"], help="Confidence < 95% or requires manual editorial review")
kpi4.metric("Active", metrics["active"], help="Currently accepting applications")
kpi5.metric("Expiring Soon", metrics["expiring_soon"], help="Deadline within 15 days")
kpi6.metric("Expired", metrics["expired"], help="Past application deadline")
kpi7.metric("Avg Confidence", f"{metrics['avg_confidence']}%", help="Mean algorithmic confidence score")

st.divider()

# Sidebar Controls & Actions
with st.sidebar:
    st.header("⚙️ Crawler Operations")
    
    st.subheader("Run Intelligent Crawler")
    if st.button("🚀 Trigger Live Crawl", use_container_width=True):
        with st.status("Crawling official sources and extracting guidelines...", expanded=True) as status:
            logs = []
            def cb(msg):
                logs.append(msg)
                st.write(msg)
            run = orchestrator.run_full_crawl(live_network=True, log_callback=cb)
            status.update(label="Crawl Completed Successfully!", state="complete", expanded=False)
        st.success(f"Crawl finished! Processed {run.total_discovered} scholarships.")
        st.rerun()

    if st.button("🔄 Simulate Multi-Run Changes (Demo)", use_container_width=True):
        with st.status("Executing Run 1 (Baseline) & Run 2 (Change Detection)...", expanded=True) as status:
            logs = []
            def cb(msg):
                st.write(msg)
            orchestrator.simulate_multirun_changes(log_callback=cb)
            status.update(label="Multi-Run Simulation Completed!", state="complete", expanded=False)
        st.success("Changes detected and logged to audit table!")
        st.rerun()

    st.divider()
    st.header("📥 Export Intelligence Data")
    json_data = db.export_to_json()
    st.download_button(
        label="Download Full JSON",
        data=json_data,
        file_name="scholarship_intelligence_export.json",
        mime="application/json",
        use_container_width=True
    )
    csv_data = db.export_to_csv()
    st.download_button(
        label="Download CSV Table",
        data=csv_data,
        file_name="scholarships_summary.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.divider()
    st.markdown("### ℹ️ Assignment Criteria")
    st.markdown("""
    - **Authenticity**: 100% Primary Source Backed
    - **Confidence Score**: Algorithmic (Non-LLM)
    - **Verified Threshold**: $\ge 95\%$
    - **Anti-Hallucination**: Grounded field quotes
    - **Audit Log**: SQLite `change_history`
    """)

# Main Tabs
tab_explore, tab_audit, tab_analytics = st.tabs([
    "🔍 Search & Explore Scholarships", 
    "🕒 Change History & Audit Logs", 
    "📊 Verification & Authority Analytics"
])

# ----------------------------------------------------
# TAB 1: Search & Explore Scholarships
# ----------------------------------------------------
with tab_explore:
    # Filter Bar
    col_search, col_status, col_type, col_conf = st.columns([3, 2, 2, 2])
    
    with col_search:
        search_query = st.text_input("🔎 Search by Name, Provider, Keywords, State", placeholder="e.g. Reliance, AICTE, Girl, Engineering, Maharashtra")
    
    with col_status:
        status_options = ["ALL", "ACTIVE", "EXPIRING_SOON", "EXPIRED", "REVIEW_REQUIRED"]
        selected_status = st.selectbox("Status", status_options)
        
    with col_type:
        type_options = ["ALL", "Government Central", "Government State", "Corporate CSR", "Foundation / Trust", "University", "International"]
        selected_type = st.selectbox("Source Type", type_options)
        
    with col_conf:
        min_conf = st.slider("Min Confidence (%)", min_value=0.0, max_value=100.0, value=0.0, step=5.0)

    # Fetch Filtered Scholarships
    filtered_schs = db.get_all_scholarships(
        search_term=search_query,
        status_filter=selected_status,
        source_type_filter=selected_type,
        min_confidence=min_conf
    )

    st.caption(f"Showing **{len(filtered_schs)}** scholarships matching criteria")

    if not filtered_schs:
        st.info("No scholarships match the selected filters. Try broadening your query.")
    else:
        # Render cards & detail expanders
        for sch in filtered_schs:
            # Status Badge Styling
            badge_color = {
                "ACTIVE": "#10B981",
                "EXPIRING_SOON": "#F59E0B",
                "EXPIRED": "#EF4444",
                "REVIEW_REQUIRED": "#6B7280",
                "NO_LONGER_VERIFIABLE": "#DC2626"
            }.get(sch.status, "#6B7280")

            with st.expander(f"**{sch.name}** — *{sch.provider}* | **Confidence: {sch.confidence_score}%**", expanded=False):
                # Header info row
                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                with c1:
                    st.markdown(f"**Provider:** {sch.provider}")
                    st.markdown(f"**Source Type:** `{sch.source_type}`")
                with c2:
                    st.markdown(f"**Status:** <span style='background-color:{badge_color}; color:white; padding: 2px 8px; border-radius: 4px; font-weight:600; font-size:12px;'>{sch.status}</span>", unsafe_allow_html=True)
                    st.markdown(f"**Deadline:** `{sch.deadline}`")
                with c3:
                    st.markdown(f"**Confidence Score:** **{sch.confidence_score}%**")
                    st.markdown(f"**Last Verified:** `{sch.last_verified[:10]}`")
                with c4:
                    if sch.official_source_url and sch.official_source_url.startswith("http"):
                        st.markdown(f"🌐 [Official Portal]({sch.official_source_url})")
                    if sch.application_url and sch.application_url.startswith("http"):
                        st.markdown(f"📝 [Apply Now]({sch.application_url})")

                st.markdown("---")

                # Core Details Grid
                d1, d2 = st.columns(2)
                with d1:
                    st.markdown("#### 📋 Core Eligibility & Criteria")
                    st.markdown(f"• **Amount / Benefit:** {sch.amount_benefit}")
                    st.markdown(f"• **Education Level:** {sch.course_education_level}")
                    st.markdown(f"• **Academic Requirements:** {sch.academic_requirements}")
                    st.markdown(f"• **Income Criteria:** {sch.income_criteria}")
                    st.markdown(f"• **Gender:** {sch.gender_criteria}")
                    st.markdown(f"• **Category / Quota:** {sch.category_criteria}")
                    st.markdown(f"• **Domicile / State:** {sch.domicile_state}")

                with d2:
                    st.markdown("#### 🎯 Administration & Process")
                    st.markdown(f"• **Institution Criteria:** {sch.institution_requirements}")
                    st.markdown(f"• **Documents Required:** {sch.documents_required}")
                    st.markdown(f"• **Selection Process:** {sch.selection_process}")
                    st.markdown(f"• **Renewal Requirements:** {sch.renewal_requirements}")
                    st.markdown(f"• **Opening Date:** {sch.opening_date}")
                    st.markdown(f"• **Content Hash:** `{sch.content_hash[:16]}...`")

                # Section 4: Confidence Score Breakdown ('Why this score?')
                st.markdown("#### 🛡️ Confidence Score Breakdown ('Why this score?')")
                conf_reasons = sch.confidence_reasons or {}
                
                cf1, cf2 = st.columns([1, 2])
                with cf1:
                    st.metric("Algorithmic Confidence", f"{sch.confidence_score}%")
                    if sch.confidence_score >= 95.0:
                        st.success("✅ **STATUS: VERIFIED** (Meets ≥ 95% threshold)")
                    else:
                        st.warning("⚠️ **STATUS: REVIEW REQUIRED** (< 95% threshold)")

                with cf2:
                    st.markdown("**Evidence-Based Check Criteria:**")
                    for k, v in conf_reasons.items():
                        if k == "total_score":
                            continue
                        if isinstance(v, dict):
                            st_icon = "✅" if v.get("status") == "PASS" else ("⚠️" if v.get("status") == "WARNING" else "❌")
                            st.markdown(f"{st_icon} **{k.replace('_', ' ').title()}:** {v.get('details', '')} *(+{v.get('score', 0)} / {v.get('max', 0)} pts)*")
                        else:
                            st.markdown(f"• **{k.replace('_', ' ').title()}:** {v}")

                # Section 5: Ground-Truth Source Evidence Tracing
                st.markdown("#### 🔍 Verbatim Source Evidence Trace (Anti-Hallucination Grounding)")
                st.caption("Every critical field is linked directly to exact textual citations parsed from the official source gazette.")
                
                evidence = sch.evidence or {}
                if evidence:
                    for ev_field, ev_text in evidence.items():
                        st.info(f"📌 **{ev_field.replace('_', ' ').title()}:** \"*{ev_text}*\"")
                else:
                    st.markdown("*No specific text snippet cached.*")

                # Section 7: Change History for this scholarship
                sch_changes = db.get_change_history(scholarship_id=sch.id)
                if sch_changes:
                    st.markdown("#### 🕒 Detected Changes for this Scholarship")
                    ch_rows = []
                    for ch in sch_changes:
                        ch_rows.append({
                            "Field": ch.field_name,
                            "Old Value": ch.old_value,
                            "New Value": ch.new_value,
                            "Detected At": ch.detected_at[:19],
                            "Evidence": ch.evidence
                        })
                    st.table(pd.DataFrame(ch_rows))

# ----------------------------------------------------
# TAB 2: Change History & Audit Logs
# ----------------------------------------------------
with tab_audit:
    st.subheader("🕒 Change Detection & Historical Audit Log")
    st.markdown("""
    The crawler continuously detects and retains all updates (deadlines, benefit revisions, eligibility alterations)
    without overwriting past data blindly.
    """)
    
    all_changes = db.get_change_history(limit=200)
    if not all_changes:
        st.info("No changes recorded yet. Click 'Simulate Multi-Run Changes' in the sidebar to view live change detection.")
    else:
        change_data = []
        for ch in all_changes:
            change_data.append({
                "Scholarship": ch.scholarship_name,
                "Field Modified": ch.field_name,
                "Previous Value": ch.old_value,
                "New Value": ch.new_value,
                "Detected Timestamp": ch.detected_at[:19],
                "Source URL": ch.source_url,
                "Supporting Evidence": ch.evidence
            })
        st.dataframe(pd.DataFrame(change_data), use_container_width=True)

    st.markdown("---")
    st.subheader("📜 Recent Crawler Runs")
    crawl_runs = db.get_crawl_runs(limit=10)
    if crawl_runs:
        run_data = []
        for r in crawl_runs:
            run_data.append({
                "Run ID": r.run_id,
                "Started At": r.started_at[:19],
                "Completed At": r.completed_at[:19] if r.completed_at else "In Progress",
                "Discovered": r.total_discovered,
                "Verified (≥95%)": r.total_verified,
                "Changes Detected": r.total_changes_detected,
                "Expired": r.total_expired,
                "Status": r.status
            })
        st.dataframe(pd.DataFrame(run_data), use_container_width=True)

# ----------------------------------------------------
# TAB 3: Analytics & Authority Distribution
# ----------------------------------------------------
with tab_analytics:
    st.subheader("📊 Verification & Authority Analytics")
    
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Distribution by Source Type")
        if metrics["source_type_dist"]:
            df_src = pd.DataFrame(list(metrics["source_type_dist"].items()), columns=["Source Type", "Count"])
            st.bar_chart(df_src.set_index("Source Type"))

    with c2:
        st.markdown("#### Distribution by Status")
        if metrics["status_dist"]:
            df_st = pd.DataFrame(list(metrics["status_dist"].items()), columns=["Status", "Count"])
            st.bar_chart(df_st.set_index("Status"))

    st.markdown("---")
    st.markdown("#### 🎯 Verification & Confidence Formula Breakdown")
    st.markdown(r"""
    The deterministic confidence score is computed as:
    $$\text{Confidence Score} = W_{\text{domain}} + W_{\text{live}} + W_{\text{app}} + W_{\text{elig}} + W_{\text{date}} + W_{\text{fresh}} - \text{Penalties}$$
    
    - **Official Domain Authority ($W_{\text{domain}} = 30\%$)**: Government (`.gov.in`, `.nic.in` = 30 pts), Universities (`.ac.in` = 28 pts), Official Corporate CSR / Foundations (27 pts).
    - **Primary Source Reachability ($W_{\text{live}} = 20\%$)**: HTTP 200 OK + active scheme content length.
    - **Application Portal Link ($W_{\text{app}} = 15\%$)**: Direct interactive student registration / portal link.
    - **Eligibility Grounding ($W_{\text{elig}} = 15\%$)**: Verbatim text citations supporting academic, income, and category eligibility.
    - **Timeline & Deadline Support ($W_{\text{date}} = 10\%$)**: Explicit closing dates parsed and grounded.
    - **Information Freshness ($W_{\text{fresh}} = 10\%$)**: Current active academic cycle without contradiction.
    - **Verified Threshold**: A scholarship is only labelled **`VERIFIED`** if $\text{Confidence} \ge 95\%$.
    """)
