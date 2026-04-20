# SART PDF Accessibility Checker

Web tool for scanning newsletter PDFs for WCAG 2.1 accessibility issues using Adobe's Accessibility Checker API (same engine as Adobe Acrobat Pro).

**Author:** Ibraheem Qureshi (IQ) — UF IFAS Florida SART

---

## Features

- Upload one or more PDFs and scan for accessibility issues
- Results match Adobe Acrobat Pro's Accessibility Checker exactly
- Generates professional PDF reports with step-by-step fix instructions
- Time estimates for each fix
- Batch processing with downloadable zip of all reports

## Quick Start (Local)

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd sart-accessibility-checker

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create secrets file
mkdir -p .streamlit
cat > .streamlit/secrets.toml << EOF
ADOBE_CLIENT_ID = "your_client_id_here"
ADOBE_CLIENT_SECRET = "your_client_secret_here"
EOF

# 4. Run the app
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Deploy to Streamlit Cloud (Free)

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Sign in with GitHub
4. Click **New app** → select your repo → set main file to `app.py`
5. Go to **Advanced settings** → **Secrets** and add:
   ```toml
   ADOBE_CLIENT_ID = "your_client_id_here"
   ADOBE_CLIENT_SECRET = "your_client_secret_here"
   ```
6. Click **Deploy** — you'll get a public URL like `https://sart-accessibility-checker.streamlit.app`

## Project Structure

```
sart-accessibility-checker/
├── app.py                  # Streamlit web interface
├── checker.py              # Adobe API + PDF report generation
├── requirements.txt        # Python dependencies
├── .streamlit/
│   └── config.toml         # Theme configuration
└── README.md
```

## Adobe API Setup

1. Go to [Adobe Developer Console](https://developer.adobe.com/console)
2. Create a project with **PDF Services API**
3. Use **OAuth Server-to-Server** credentials
4. Copy the Client ID and Client Secret

Free tier: 500 document transactions/month.

## Tech Stack

- **Scanner:** Adobe PDF Services API (PDFAccessibilityCheckerJob)
- **Reports:** ReportLab (PDF generation)
- **UI:** Streamlit
- **Standard:** WCAG 2.1 AA / PDF/UA
