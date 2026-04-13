import streamlit as st
import requests
import pandas as pd
import io
import os
from dotenv import load_dotenv

load_dotenv()

# ── CONFIG ────────────────────────────────────────────────────────────────────
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# ── PAGE SETUP ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BFSI Keyword Intelligence",
    page_icon="🔍",
    layout="wide",
)

# ── STYLES ────────────────────────────────────────────────────────────────────
st.markdown("""
    <style>
        .main-header {
            font-size: 2rem;
            font-weight: 700;
            color: #1a1a2e;
            margin-bottom: 0.2rem;
        }
        .sub-header {
            font-size: 1rem;
            color: #666;
            margin-bottom: 2rem;
        }
        .metric-card {
            background: #f8f9fa;
            border-radius: 10px;
            padding: 1rem;
            text-align: center;
            border: 1px solid #e0e0e0;
        }
        .stage-pill {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        .success-box {
            background: #d4edda;
            border: 1px solid #c3e6cb;
            border-radius: 8px;
            padding: 1rem;
            color: #155724;
        }
        .error-box {
            background: #f8d7da;
            border: 1px solid #f5c6cb;
            border-radius: 8px;
            padding: 1rem;
            color: #721c24;
        }
    </style>
""", unsafe_allow_html=True)

# ── HEADER ────────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">🔍 BFSI Keyword Intelligence Tool</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Classify search terms into funnel stages and themes for CRO optimization</div>', unsafe_allow_html=True)

st.divider()

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuration")

    client_name = st.text_input(
        "Client Name",
        placeholder="e.g. Kapitus, BlueVine",
        help="Used to detect branded keywords and misspellings",
    )

    # Fetch product types from backend
    try:
        resp = requests.get(f"{BACKEND_URL}/product-types", timeout=5)
        product_types = resp.json().get("product_types", [])
    except Exception:
        product_types = [
            "Business Loans", "Credit Cards", "Insurance",
            "Mutual Funds", "Personal Loans", "Home Loans",
            "Auto Loans", "Other BFSI",
        ]

    product_type = st.selectbox(
        "Product Type",
        options=product_types,
        help="Select the primary BFSI product being analyzed",
    )

    st.divider()

    st.markdown("### 📋 Instructions")
    st.markdown("""
    1. Enter your **client name**
    2. Select the **product type**
    3. Upload an Excel file with a **'Search Term'** column
    4. Click **Analyze Keywords**
    5. Preview results and **download** the output
    """)

    st.divider()

    st.markdown("### 🎯 Funnel Stages")
    stages = {
        "🟣 Awareness": "Pure info seeking",
        "🔵 Education": "Comparing options",
        "🟡 Consideration": "Checking eligibility",
        "🟠 Intent": "Looking for a lender",
        "🔴 Action": "Ready to convert",
    }
    for stage, desc in stages.items():
        st.markdown(f"**{stage}** — {desc}")

# ── MAIN AREA ─────────────────────────────────────────────────────────────────
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📁 Upload Keywords File")
    uploaded_file = st.file_uploader(
        "Upload Excel file with 'Search Term' column",
        type=["xlsx", "xls"],
        help="Your file must have a column named 'Search Term'",
    )

with col2:
    st.subheader("📥 Sample File")
    st.markdown("Download a sample file to get started:")

    sample_df = pd.DataFrame({
        "Search Term": [
            "what is a business loan",
            "best small business loans 2025",
            "how to qualify for sba loan",
            "apply for business loan online",
            "same day business funding",
            "Kapitus business loans",
        ]
    })

    sample_buffer = io.BytesIO()
    with pd.ExcelWriter(sample_buffer, engine="openpyxl") as writer:
        sample_df.to_excel(writer, index=False)
    sample_buffer.seek(0)

    st.download_button(
        label="⬇️ Download Sample File",
        data=sample_buffer,
        file_name="sample_keywords.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

st.divider()

# ── ANALYZE BUTTON ────────────────────────────────────────────────────────────
if uploaded_file:
    if not client_name.strip():
        st.warning("⚠️ Please enter a client name in the sidebar before analyzing.")
    else:
        if st.button("🚀 Analyze Keywords", type="primary", width='stretch'):

            with st.spinner("Analyzing keywords... this may take a moment ⏳"):
                try:
                    # Call backend
                    response = requests.post(
                        f"{BACKEND_URL}/classify-batch",
                        files={"file": (uploaded_file.name, uploaded_file.getvalue())},
                        data={
                            "client_name": client_name,
                            "product_type": product_type,
                        },
                        timeout=300,
                    )

                    if response.status_code == 200:
                        data = response.json()
                        results = data["results"]
                        total = data["total"]

                        # Build dataframe
                        df_results = pd.DataFrame([
                            {
                                "Keyword": r["keyword"],
                                "Funnel Stage": r["funnel_stage"],
                                "Primary Theme": r["primary_theme"],
                                "Sub Theme": r["sub_theme"],
                                "Branded": r["branded"],
                            }
                            for r in results
                        ])

                        # ── SUCCESS MESSAGE ───────────────────────────────
                        st.markdown(f"""
                            <div class="success-box">
                                ✅ Successfully analyzed <strong>{total}</strong> keywords
                                for <strong>{client_name}</strong> — {product_type}
                            </div>
                        """, unsafe_allow_html=True)

                        st.divider()

                        # ── METRICS ───────────────────────────────────────
                        st.subheader("📊 Summary")

                        m1, m2, m3, m4, m5 = st.columns(5)

                        stage_counts = df_results["Funnel Stage"].value_counts()
                        branded_counts = df_results["Branded"].value_counts()

                        with m1:
                            st.metric("Total Keywords", total)
                        with m2:
                            st.metric("Branded", branded_counts.get("Branded", 0))
                        with m3:
                            st.metric("Competitor", branded_counts.get("Competitor", 0))
                        with m4:
                            st.metric("Action Stage", stage_counts.get("Action", 0))
                        with m5:
                            st.metric("Awareness Stage", stage_counts.get("Awareness", 0))

                        st.divider()

                        # ── FUNNEL BREAKDOWN ──────────────────────────────
                        st.subheader("🎯 Funnel Stage Breakdown")

                        funnel_order = ["Awareness", "Education", "Consideration", "Intent", "Action"]
                        funnel_cols = st.columns(len(funnel_order))

                        colors = {
                            "Awareness": "#9b59b6",
                            "Education": "#3498db",
                            "Consideration": "#f1c40f",
                            "Intent": "#e67e22",
                            "Action": "#e74c3c",
                        }

                        for i, stage in enumerate(funnel_order):
                            count = stage_counts.get(stage, 0)
                            pct = round((count / total) * 100, 1) if total > 0 else 0
                            with funnel_cols[i]:
                                st.markdown(f"""
                                    <div class="metric-card">
                                        <div style="font-size:1.8rem;font-weight:700;
                                        color:{colors[stage]}">{count}</div>
                                        <div style="font-size:0.85rem;font-weight:600">{stage}</div>
                                        <div style="font-size:0.75rem;color:#888">{pct}%</div>
                                    </div>
                                """, unsafe_allow_html=True)

                        st.divider()

                        # ── THEME BREAKDOWN ───────────────────────────────
                        st.subheader("🏷️ Theme Breakdown")

                        theme_counts = df_results["Primary Theme"].value_counts().reset_index()
                        theme_counts.columns = ["Theme", "Count"]
                        st.bar_chart(theme_counts.set_index("Theme"))

                        st.divider()

                        # ── PREVIEW TABLE ─────────────────────────────────
                        st.subheader("👁️ Preview (first 20 rows)")

                        st.dataframe(
                            df_results.head(20),
                            width='stretch',
                            hide_index=True,
                        )

                        st.divider()

                        # ── DOWNLOAD ──────────────────────────────────────
                        st.subheader("⬇️ Download Full Results")

                        # Build output excel
                        output_buffer = io.BytesIO()
                        output_df = df_results[["Keyword", "Funnel Stage", "Primary Theme", "Sub Theme"]]

                        with pd.ExcelWriter(output_buffer, engine="openpyxl") as writer:
                            output_df.to_excel(
                                writer,
                                index=False,
                                sheet_name="Keyword Intelligence",
                            )
                            worksheet = writer.sheets["Keyword Intelligence"]
                            for col in worksheet.columns:
                                max_len = max(
                                    len(str(cell.value or "")) for cell in col
                                )
                                worksheet.column_dimensions[
                                    col[0].column_letter
                                ].width = min(max_len + 4, 60)

                        output_buffer.seek(0)

                        st.download_button(
                            label="📥 Download Keyword Intelligence Report",
                            data=output_buffer,
                            file_name=f"keyword_intelligence_{client_name.replace(' ', '_')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width='stretch',
                            type="primary",
                        )

                    else:
                        error_detail = response.json().get("detail", "Unknown error")
                        st.markdown(f"""
                            <div class="error-box">
                                ❌ Error: {error_detail}
                            </div>
                        """, unsafe_allow_html=True)

                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot connect to backend. Make sure the FastAPI server is running on port 8000.")
                except requests.exceptions.Timeout:
                    st.error("❌ Request timed out. Try with a smaller batch of keywords.")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {str(e)}")

else:
    st.info("👆 Upload an Excel file to get started.")

# ── FOOTER ────────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    "<div style='text-align:center;color:#aaa;font-size:0.8rem'>"
    "BFSI Keyword Intelligence Tool • Powered by GPT-4o mini + ChromaDB"
    "</div>",
    unsafe_allow_html=True,
)
