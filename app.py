"""
SART PDF Accessibility Checker - Web Interface
================================================

Streamlit web app for scanning PDFs using Adobe's Accessibility Checker API.
Upload PDFs, scan for accessibility issues, download professional reports.

Author: Ibraheem Qureshi (IQ) - UF IFAS Florida SART
"""

import streamlit as st
import time
import json
import zipfile
from io import BytesIO
from datetime import datetime
from checker import run_adobe_check, generate_pdf_report, get_score, get_failures, estimate_total_time

# ─────────────────────────────────────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="SART PDF Accessibility Checker",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* Global */
    .block-container { padding-top: 2rem; max-width: 960px; }
    
    /* Header */
    .app-header {
        background: linear-gradient(135deg, #003D7C 0%, #0056A8 100%);
        color: white;
        padding: 2rem 2.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
    }
    .app-header h1 {
        color: white !important;
        font-size: 1.75rem;
        font-weight: 700;
        margin: 0 0 0.25rem 0;
        letter-spacing: -0.5px;
    }
    .app-header p {
        color: rgba(255,255,255,0.85);
        font-size: 0.95rem;
        margin: 0;
    }
    .app-header .badge {
        display: inline-block;
        background: rgba(255,255,255,0.15);
        border: 1px solid rgba(255,255,255,0.25);
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        font-size: 0.75rem;
        margin-top: 0.75rem;
        color: rgba(255,255,255,0.9);
    }

    /* Score cards */
    .score-row {
        display: flex;
        gap: 1rem;
        margin: 1rem 0 1.5rem 0;
    }
    .score-card {
        flex: 1;
        text-align: center;
        padding: 1.25rem 1rem;
        border-radius: 10px;
        background: #F7F8FA;
        border: 1px solid #E8EAF0;
    }
    .score-card .value {
        font-size: 2rem;
        font-weight: 700;
        line-height: 1;
    }
    .score-card .label {
        font-size: 0.8rem;
        color: #666;
        margin-top: 0.35rem;
    }
    .score-green .value { color: #2E7D32; }
    .score-red .value { color: #C62828; }
    .score-blue .value { color: #1565C0; }
    .score-main .value { font-size: 2.5rem; }
    
    /* Result cards */
    .result-card {
        background: white;
        border: 1px solid #E8EAF0;
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 0.75rem;
    }
    .result-card h4 {
        margin: 0 0 0.5rem 0;
        font-size: 1rem;
    }
    
    /* Check rows */
    .check-pass { color: #2E7D32; padding: 0.15rem 0; font-size: 0.9rem; }
    .check-fail { color: #C62828; font-weight: 600; padding: 0.15rem 0; font-size: 0.9rem; }
    .check-manual { color: #1565C0; padding: 0.15rem 0; font-size: 0.9rem; }
    
    /* File card */
    .file-result {
        background: white;
        border: 1px solid #E8EAF0;
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1rem;
        border-left: 4px solid #003D7C;
    }
    .file-result h3 {
        font-size: 1.1rem;
        margin: 0 0 0.25rem 0;
        color: #1A1A1A;
    }
    .file-result .meta {
        font-size: 0.85rem;
        color: #666;
    }

    /* Fix guide */
    .fix-card {
        background: #FFF8F6;
        border: 1px solid #FFE0D6;
        border-left: 4px solid #C62828;
        border-radius: 8px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
    }
    .fix-card h4 { color: #C62828; margin: 0 0 0.35rem 0; font-size: 0.95rem; }
    .fix-card .time { color: #1565C0; font-size: 0.85rem; font-style: italic; }
    .fix-card .step { color: #333; font-size: 0.85rem; padding: 0.1rem 0 0.1rem 1rem; }

    /* Footer */
    .app-footer {
        text-align: center;
        color: #999;
        font-size: 0.8rem;
        padding: 2rem 0 1rem 0;
        border-top: 1px solid #E8EAF0;
        margin-top: 2rem;
    }

    /* Hide Streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    .stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────

st.markdown("""
<div class="app-header">
    <h1>📋 SART PDF Accessibility Checker</h1>
    <p>Upload newsletter PDFs to scan for WCAG 2.1 accessibility issues and generate fix reports.</p>
    <span class="badge">Powered by Adobe PDF Services API — same engine as Adobe Acrobat Pro</span>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Credentials check
# ─────────────────────────────────────────────────────────────────────────────

def get_credentials():
    """Get Adobe API credentials from Streamlit secrets or env vars."""
    try:
        client_id = st.secrets["ADOBE_CLIENT_ID"]
        client_secret = st.secrets["ADOBE_CLIENT_SECRET"]
        return client_id, client_secret
    except Exception:
        pass
    
    import os
    client_id = os.getenv('PDF_SERVICES_CLIENT_ID')
    client_secret = os.getenv('PDF_SERVICES_CLIENT_SECRET')
    if client_id and client_secret:
        return client_id, client_secret
    
    return None, None

client_id, client_secret = get_credentials()

if not client_id or not client_secret:
    st.error("⚠️ Adobe API credentials not configured. Add `ADOBE_CLIENT_ID` and `ADOBE_CLIENT_SECRET` to Streamlit secrets or environment variables.")
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# File upload
# ─────────────────────────────────────────────────────────────────────────────

uploaded_files = st.file_uploader(
    "Drop your PDF files here",
    type=["pdf"],
    accept_multiple_files=True,
    help="Upload one or more PDF files to check for accessibility issues."
)

if not uploaded_files:
    st.markdown("""
    <div style="text-align: center; padding: 3rem 2rem; color: #999;">
        <p style="font-size: 2.5rem; margin-bottom: 0.5rem;">📄</p>
        <p style="font-size: 1.1rem; color: #666;">Upload PDFs above to get started</p>
        <p style="font-size: 0.85rem;">Supports multiple files — each gets its own report</p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# Scan button
# ─────────────────────────────────────────────────────────────────────────────

file_count = len(uploaded_files)
file_names = ", ".join(f.name for f in uploaded_files)

st.markdown(f"""
<div class="result-card">
    <h4>📁 {file_count} file{'s' if file_count > 1 else ''} selected</h4>
    <p style="color: #666; font-size: 0.9rem; margin: 0;">{file_names}</p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    scan_clicked = st.button(
        f"🔍  Scan {file_count} file{'s' if file_count > 1 else ''} for accessibility issues",
        use_container_width=True,
        type="primary",
    )

if not scan_clicked and 'results' not in st.session_state:
    st.stop()

# ─────────────────────────────────────────────────────────────────────────────
# Run scans
# ─────────────────────────────────────────────────────────────────────────────

if scan_clicked:
    results = {}
    progress = st.progress(0, text="Preparing...")
    status_text = st.empty()

    for i, uploaded_file in enumerate(uploaded_files):
        filename = uploaded_file.name
        progress_pct = i / file_count
        progress.progress(progress_pct, text=f"Scanning {filename}... ({i+1}/{file_count})")
        status_text.markdown(f"⏳ Uploading **{filename}** to Adobe's checker...")

        start_time = time.time()
        pdf_bytes = uploaded_file.read()
        success, report_data, error = run_adobe_check(pdf_bytes, client_id, client_secret)
        elapsed = time.time() - start_time

        if success:
            pdf_report = generate_pdf_report(report_data, filename)
            results[filename] = {
                'report': report_data,
                'pdf_bytes': pdf_report,
                'json_str': json.dumps(report_data, indent=2),
                'time': round(elapsed, 1),
                'error': None,
            }
            status_text.markdown(f"✅ **{filename}** scanned in {elapsed:.1f}s")
        else:
            results[filename] = {
                'report': None,
                'pdf_bytes': None,
                'json_str': None,
                'time': round(elapsed, 1),
                'error': error,
            }
            status_text.markdown(f"❌ **{filename}** failed: {error}")

        if i < file_count - 1:
            time.sleep(2)

    progress.progress(1.0, text="Complete!")
    time.sleep(0.5)
    progress.empty()
    status_text.empty()
    st.session_state['results'] = results

# ─────────────────────────────────────────────────────────────────────────────
# Display results
# ─────────────────────────────────────────────────────────────────────────────

if 'results' not in st.session_state:
    st.stop()

results = st.session_state['results']
successful = {k: v for k, v in results.items() if v['report'] is not None}
failed_scans = {k: v for k, v in results.items() if v['report'] is None}

st.markdown("---")

# ── Download all button ──
if len(successful) > 1:
    zip_buf = BytesIO()
    with zipfile.ZipFile(zip_buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        for fname, data in successful.items():
            base = fname.rsplit('.', 1)[0]
            zf.writestr(f"{base}_report.pdf", data['pdf_bytes'])
            zf.writestr(f"{base}_report.json", data['json_str'])
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.download_button(
            label=f"📦  Download all {len(successful)} reports (.zip)",
            data=zip_buf.getvalue(),
            file_name=f"accessibility_reports_{datetime.now().strftime('%Y%m%d')}.zip",
            mime="application/zip",
            use_container_width=True,
        )

# ── Per-file results ──
for filename, data in results.items():
    if data['error']:
        st.error(f"**{filename}** — Scan failed: {data['error']}")
        continue

    report = data['report']
    metrics = get_score(report)
    failures = get_failures(report)
    detailed = report.get('Detailed Report', {})

    # Score color
    if metrics['score'] >= 80:
        score_color = "#2E7D32"
    elif metrics['score'] >= 60:
        score_color = "#F57F17"
    else:
        score_color = "#C62828"

    # File header + scores
    st.markdown(f"""
    <div class="file-result">
        <h3>📄 {filename}</h3>
        <p class="meta">Scanned in {data['time']}s &nbsp;|&nbsp; {datetime.now().strftime('%B %d, %Y')}</p>
    </div>
    <div class="score-row">
        <div class="score-card score-main">
            <div class="value" style="color: {score_color}">{metrics['score']}%</div>
            <div class="label">Score</div>
        </div>
        <div class="score-card score-green">
            <div class="value">{metrics['passed']}</div>
            <div class="label">Passed</div>
        </div>
        <div class="score-card score-red">
            <div class="value">{metrics['failed']}</div>
            <div class="label">Failed</div>
        </div>
        <div class="score-card score-blue">
            <div class="value">{metrics['manual']}</div>
            <div class="label">Manual Check</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Checks by category
    with st.expander(f"📋 View all {metrics['total']} checks", expanded=False):
        for category, checks in detailed.items():
            cat_fails = sum(1 for c in checks if c['Status'] != 'Passed')
            cat_label = f"**{category}**" + (f" ({cat_fails} issue{'s' if cat_fails != 1 else ''})" if cat_fails > 0 else "")
            st.markdown(cat_label)

            for check in checks:
                if check['Status'] == 'Passed':
                    st.markdown(f'<div class="check-pass">✓ {check["Rule"]}</div>', unsafe_allow_html=True)
                elif check['Status'] == 'Failed':
                    st.markdown(f'<div class="check-fail">✗ {check["Rule"]} — Failed</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="check-manual">? {check["Rule"]} — Needs manual check</div>', unsafe_allow_html=True)
            st.markdown("")

    # Fix guide
    if failures:
        total_time = estimate_total_time(failures)
        with st.expander(f"🔧 Fix guide — {len(failures)} issue{'s' if len(failures) != 1 else ''} ({total_time})", expanded=True):
            for idx, f in enumerate(failures, 1):
                steps_html = "".join(
                    f'<div class="step">{s}</div>'
                    for s in f['steps']
                )
                st.markdown(f"""
                <div class="fix-card">
                    <h4>Issue {idx}: {f['rule']} <span style="font-weight:400; color:#666;">({f['category']})</span></h4>
                    <div class="time">{f['time']}</div>
                    <p style="font-size: 0.85rem; margin: 0.5rem 0 0.25rem 0;"><b>Fix:</b> {f['fix']}</p>
                    {steps_html}
                </div>
                """, unsafe_allow_html=True)

    # Download buttons
    base = filename.rsplit('.', 1)[0]
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            label="📄 Download PDF report",
            data=data['pdf_bytes'],
            file_name=f"{base}_report.pdf",
            mime="application/pdf",
            key=f"pdf_{filename}",
            use_container_width=True,
        )
    with col2:
        st.download_button(
            label="📊 Download JSON data",
            data=data['json_str'],
            file_name=f"{base}_report.json",
            mime="application/json",
            key=f"json_{filename}",
            use_container_width=True,
        )

    st.markdown("---")

# ── Footer ──
st.markdown(f"""
<div class="app-footer">
    PDF Accessibility Checker v3.0 &nbsp;|&nbsp; 
    Ibraheem Qureshi (IQ) - UF IFAS Florida SART &nbsp;|&nbsp; 
    Adobe PDF Services API &nbsp;|&nbsp; 
    WCAG 2.1 / PDF/UA
</div>
""", unsafe_allow_html=True)
