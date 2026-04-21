# SART PDF Accessibility Checker

Scans newsletter PDFs for WCAG 2.1 accessibility issues using Adobe's PDF Accessibility Checker API. Generates reports with fix instructions for Adobe Acrobat Pro.

Built for UF IFAS Florida SART.

## Setup

```bash
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
ADOBE_CLIENT_ID = "your_client_id"
ADOBE_CLIENT_SECRET = "your_client_secret"
```

Get credentials from [Adobe Developer Console](https://developer.adobe.com/console) > Project > OAuth Server-to-Server.

## Run

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`.

## Deploy (Streamlit Cloud)

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo, set main file to `app.py`
4. Add secrets in Advanced Settings
5. Deploy

## Files

- `app.py` - web interface
- `checker.py` - Adobe API calls + PDF report generation
- `requirements.txt` - dependencies
- `.streamlit/config.toml` - theme
