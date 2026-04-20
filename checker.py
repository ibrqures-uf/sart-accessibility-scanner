"""
checker.py - Core accessibility checking logic
================================================

Adobe PDF Services API integration + PDF report generation.
Used by the Streamlit web app and CLI.

Author: Ibraheem Qureshi (IQ) - UF IFAS Florida SART
"""

import os
import json
import re
from io import BytesIO
from datetime import datetime
from typing import Dict, Optional, Tuple

# ─────────────────────────────────────────────────────────────────────────────
# Fix Instructions Database
# ─────────────────────────────────────────────────────────────────────────────

FIX_DATABASE = {
    'Title': {
        'fix': 'Add a descriptive document title and set it to display in the title bar',
        'steps': [
            'In Adobe Acrobat: File > Properties > Description > Title',
            'Enter a descriptive title (e.g., "SART Sentinel Newsletter - March 2026")',
            'Then: File > Properties > Initial View > Show > select "Document Title"',
            'Click OK to save',
        ],
        'time': '~1 minute',
    },
    'Tagged PDF': {
        'fix': 'Tag the PDF for accessibility',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Autotag Document',
            'Review the generated tags in the Tags panel',
            'Better: Re-export from Word with accessibility tags enabled',
        ],
        'time': '~15-30 minutes',
    },
    'Image-only PDF': {
        'fix': 'Run OCR to make text extractable',
        'steps': [
            'In Adobe Acrobat: Tools > Scan & OCR > Recognize Text > In This File',
            'Select the document language and click Recognize Text',
            'Then run: Tools > Accessibility > Autotag Document',
        ],
        'time': '~20-40 minutes',
    },
    'Primary language': {
        'fix': 'Set the document language',
        'steps': [
            'In Adobe Acrobat: File > Properties > Advanced',
            'In Reading Options, select language from the dropdown',
            'Click OK to save',
        ],
        'time': '~1 minute',
    },
    'Bookmarks': {
        'fix': 'Add bookmarks for document navigation',
        'steps': [
            'In Adobe Acrobat: View > Show/Hide > Navigation Panes > Bookmarks',
            'Or: Tools > Accessibility > Autotag Document (auto-generates from headings)',
            'Bookmarks auto-generate if Word uses Heading styles before export',
        ],
        'time': '~5-10 minutes',
    },
    'Accessibility permission flag': {
        'fix': 'Remove security restrictions that block screen readers',
        'steps': [
            'In Adobe Acrobat: File > Properties > Security',
            'Set Security Method to "No Security"',
        ],
        'time': '~1 minute',
    },
    'Tagged content': {
        'fix': 'Tag all document content in the structure tree',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Autotag Document',
            'Review tags in the Tags panel',
            'Decorative items should be marked as Artifacts',
        ],
        'time': '~15-30 minutes',
    },
    'Tagged annotations': {
        'fix': 'Ensure all annotations are tagged',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Reading Order',
            'Verify links and annotations appear in the Tags panel',
        ],
        'time': '~5-10 minutes',
    },
    'Tab order': {
        'fix': 'Set tab order to "Use Document Structure" on all pages',
        'steps': [
            'In Adobe Acrobat: View > Show/Hide > Navigation Panes > Page Thumbnails',
            'Select all pages (Ctrl+A)',
            'Right-click > Page Properties > Tab Order > "Use Document Structure"',
        ],
        'time': '~2-3 minutes',
    },
    'Character encoding': {
        'fix': 'Ensure all fonts have proper Unicode mappings',
        'steps': [
            'Use standard fonts in the source document',
            'Ensure "Embed fonts" is checked when saving to PDF',
        ],
        'time': '~10-15 minutes',
    },
    'Tagged multimedia': {
        'fix': 'Tag all multimedia objects and provide text alternatives',
        'steps': [
            'Verify multimedia elements appear in the tag tree',
            'Provide text alternatives or captions for audio/video content',
        ],
        'time': '~10-15 minutes',
    },
    'Screen flicker': {
        'fix': 'Remove content that causes screen flicker',
        'steps': [
            'Remove animations or scripts that flash more than 3 times per second',
        ],
        'time': '~5-10 minutes',
    },
    'Scripts': {
        'fix': 'Ensure scripts do not block accessibility',
        'steps': [
            'Verify JavaScript does not trap keyboard focus',
            'Ensure scripted content is also available without scripts',
        ],
        'time': '~10-15 minutes',
    },
    'Timed responses': {
        'fix': 'Remove or extend time limits in forms',
        'steps': [
            'Edit or remove scripts that impose timed responses',
        ],
        'time': '~5-10 minutes',
    },
    'Navigation links': {
        'fix': 'Ensure all links are properly tagged and not repetitive',
        'steps': [
            'Verify each link has a /Link tag in the Tags panel',
            'Link text should describe the destination',
        ],
        'time': '~10-15 minutes',
    },
    'Tagged form fields': {
        'fix': 'Tag all form fields in the document structure',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Autotag Document',
        ],
        'time': '~5-10 minutes',
    },
    'Field descriptions': {
        'fix': 'Add tooltip descriptions to all form fields',
        'steps': [
            'In Adobe Acrobat: Tools > Prepare Form',
            'Double-click each field > General tab > add Tooltip',
        ],
        'time': '~1-2 minutes per field',
    },
    'Figures alternate text': {
        'fix': 'Add alt text to all figures or mark decorative images as Artifacts',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Set Alternate Text',
            'Step through each figure and enter a description',
            'Alt text guidelines:',
            '  - Describe what the image conveys, not how it looks',
            '  - Be concise but informative (1-2 sentences)',
            '  - For decorative images: mark as Artifact (not Figure)',
            'Example: "Photo of SART team conducting field training exercise"',
        ],
        'time': '~1-2 minutes per image',
        'per_item': True,
    },
    'Nested alternate text': {
        'fix': 'Remove alt text from nested elements',
        'steps': [
            'In the Tags panel, find elements where parent and child both have alt text',
            'Right-click the nested element > Properties > remove the alt text',
        ],
        'time': '~2-3 minutes per element',
    },
    'Associated with content': {
        'fix': 'Ensure alt text elements are linked to page content',
        'steps': [
            'In the Tags panel, find tags with alt text but no content reference',
            'Re-tag: Tools > Accessibility > Reading Order > select content > assign tag',
        ],
        'time': '~2-3 minutes per element',
    },
    'Hides annotation': {
        'fix': 'Remove alt text from parents that hide child annotations',
        'steps': [
            'In the Tags panel, find annotations nested under elements with alt text',
            'Right-click the parent > Properties > remove alt text',
        ],
        'time': '~2-3 minutes per element',
    },
    'Other elements alternate text': {
        'fix': 'Add alt text to non-figure elements that convey information',
        'steps': [
            'In the Tags panel, find non-standard elements',
            'Right-click > Properties > add Alt text',
            'If purely decorative, change to Artifact instead',
        ],
        'time': '~2-3 minutes per element',
    },
    'Rows': {
        'fix': 'Ensure all table rows are children of Table, THead, TBody, or TFoot',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Reading Order > Table Editor',
        ],
        'time': '~5-10 minutes per table',
    },
    'TH and TD': {
        'fix': 'Tag table cells as header (TH) or data (TD) cells',
        'steps': [
            'In Table Editor: Right-click cells > Table Cell Properties',
            'Set header cells as "Header Cell", data cells as "Data Cell"',
        ],
        'time': '~5-10 minutes per table',
    },
    'Headers': {
        'fix': 'Designate header cells in each table',
        'steps': [
            'In Table Editor: Right-click first row cells > "Header Cell"',
            'In Word before export: Check "Header Row" in Table Design tab',
        ],
        'time': '~5-10 minutes per table',
    },
    'Regularity': {
        'fix': 'Ensure all rows have the same number of columns',
        'steps': [
            'In Table Editor, check that each row has equal cells',
            'For merged cells: use ColSpan/RowSpan attributes',
        ],
        'time': '~10-15 minutes per table',
    },
    'Summary': {
        'fix': "Add a summary describing each table's purpose",
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Reading Order',
            'Select table > right-click > Edit Table Summary',
            'Example: "County-by-county emergency response equipment inventory"',
        ],
        'time': '~2-3 minutes per table',
    },
    'List items': {
        'fix': 'Ensure all list items (LI) are children of a list (L)',
        'steps': [
            'In the Tags panel, verify /L contains /LI children',
            'In Word: Use proper bullet/numbered list formatting',
        ],
        'time': '~5-10 minutes',
    },
    'Lbl and LBody': {
        'fix': 'Ensure list items have proper label and body structure',
        'steps': [
            'In the Tags panel, each /LI should contain /Lbl and /LBody',
            'In Word: Use the bullet/number list buttons, do not type bullets manually',
        ],
        'time': '~5-10 minutes',
    },
    'Appropriate nesting': {
        'fix': 'Fix heading hierarchy so levels are sequential',
        'steps': [
            'In Adobe Acrobat: Tools > Accessibility > Reading Order',
            'Select text > click appropriate heading level (H1, H2, etc.)',
            'Do NOT skip levels (e.g., H1 > H3 without H2)',
            'In Word: Use Heading 1, 2, 3 styles in order',
        ],
        'time': '~10-15 minutes',
    },
}


# ─────────────────────────────────────────────────────────────────────────────
# Adobe API
# ─────────────────────────────────────────────────────────────────────────────

def run_adobe_check(pdf_bytes: bytes, client_id: str, client_secret: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
    """Call Adobe's PDF Accessibility Checker API."""
    try:
        from adobe.pdfservices.operation.auth.service_principal_credentials import ServicePrincipalCredentials
        from adobe.pdfservices.operation.exception.exceptions import ServiceApiException, ServiceUsageException, SdkException
        from adobe.pdfservices.operation.pdf_services import PDFServices
        from adobe.pdfservices.operation.pdf_services_media_type import PDFServicesMediaType
        from adobe.pdfservices.operation.pdfjobs.jobs.pdf_accessibility_checker_job import PDFAccessibilityCheckerJob
        from adobe.pdfservices.operation.pdfjobs.result.pdf_accessibility_checker_result import PDFAccessibilityCheckerResult

        credentials = ServicePrincipalCredentials(client_id=client_id, client_secret=client_secret)
        pdf_services = PDFServices(credentials=credentials)
        input_asset = pdf_services.upload(input_stream=pdf_bytes, mime_type=PDFServicesMediaType.PDF)

        job = PDFAccessibilityCheckerJob(input_asset=input_asset)
        location = pdf_services.submit(job)
        result = pdf_services.get_job_result(location, PDFAccessibilityCheckerResult)

        report_asset = result.get_result().get_report()
        stream_report = pdf_services.get_content(report_asset)
        report_bytes = stream_report.get_input_stream()
        return True, json.loads(report_bytes.decode('utf-8')), None

    except ServiceApiException as e:
        return False, None, f"Adobe API Error: {e}"
    except ServiceUsageException as e:
        return False, None, f"Quota exhausted: {e}"
    except SdkException as e:
        return False, None, f"SDK Error: {e}"
    except Exception as e:
        return False, None, f"{type(e).__name__}: {e}"


# ─────────────────────────────────────────────────────────────────────────────
# Report Helpers
# ─────────────────────────────────────────────────────────────────────────────

def get_score(report_data: Dict) -> dict:
    """Extract score metrics from report."""
    summary = report_data.get('Summary', {})
    passed = summary.get('Passed', 0)
    failed = summary.get('Failed', 0)
    manual = summary.get('Needs manual check', 0)
    skipped = summary.get('Skipped', 0)
    total = passed + failed + manual
    score = round(passed / total * 100, 1) if total > 0 else 0
    return {
        'score': score, 'passed': passed, 'failed': failed,
        'manual': manual, 'skipped': skipped, 'total': total
    }


def get_failures(report_data: Dict) -> list:
    """Extract failed checks with fix info."""
    detailed = report_data.get('Detailed Report', {})
    failures = []
    for category, checks in detailed.items():
        for check in checks:
            if check['Status'] == 'Failed':
                fix = FIX_DATABASE.get(check['Rule'], {})
                failures.append({
                    'rule': check['Rule'],
                    'category': category,
                    'description': check.get('Description', ''),
                    'fix': fix.get('fix', 'See Adobe Acrobat documentation'),
                    'steps': fix.get('steps', []),
                    'time': fix.get('time', 'Varies'),
                })
    return failures


def estimate_total_time(failures: list) -> str:
    """Calculate total estimated time range."""
    total_low, total_high = 0, 0
    for f in failures:
        nums = re.findall(r'(\d+)', f['time'])
        if len(nums) >= 2:
            total_low += int(nums[0])
            total_high += int(nums[1])
        elif len(nums) == 1:
            total_low += int(nums[0])
            total_high += int(nums[0])
    return f"~{total_low}-{total_high} minutes" if total_low != total_high else f"~{total_low} minutes"


# ─────────────────────────────────────────────────────────────────────────────
# PDF Report Generator
# ─────────────────────────────────────────────────────────────────────────────

def generate_pdf_report(report_data: Dict, filename: str) -> bytes:
    """Generate PDF report and return as bytes."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from reportlab.lib.colors import HexColor
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, HRFlowable, KeepTogether
    )

    UF_BLUE = HexColor('#003D7C')
    DARK = HexColor('#333333')
    MED = HexColor('#666666')
    LIGHT = HexColor('#F5F5F5')
    GREEN = HexColor('#2E7D32')
    RED = HexColor('#C62828')
    BLUE = HexColor('#1565C0')

    STATUS_COLORS = {'Passed': GREEN, 'Failed': RED, 'Needs manual check': BLUE}
    STATUS_ICONS = {'Passed': '\u2713', 'Failed': '\u2717', 'Needs manual check': '?'}

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle('RT', parent=styles['Title'], fontSize=22, textColor=UF_BLUE, spaceAfter=4)
    s_sub = ParagraphStyle('RS', parent=styles['Normal'], fontSize=11, textColor=MED, spaceAfter=14)
    s_cat = ParagraphStyle('RC', parent=styles['Heading2'], fontSize=14, textColor=UF_BLUE, spaceBefore=18, spaceAfter=6)
    s_body = ParagraphStyle('RB', parent=styles['Normal'], fontSize=10, textColor=DARK, spaceAfter=4)
    s_foot = ParagraphStyle('RF', parent=styles['Normal'], fontSize=8, textColor=MED, alignment=TA_CENTER)

    summary = report_data.get('Summary', {})
    detailed = report_data.get('Detailed Report', {})
    metrics = get_score(report_data)
    story = []

    # Header
    story.append(Paragraph("PDF Accessibility Checker Report", s_title))
    story.append(Paragraph("Powered by Adobe PDF Services API (same engine as Adobe Acrobat Pro)",
        ParagraphStyle('P', parent=styles['Normal'], fontSize=9, textColor=MED, spaceAfter=4)))
    story.append(Paragraph(f"File: <b>{filename}</b> &nbsp;|&nbsp; Date: <b>{datetime.now().strftime('%B %d, %Y')}</b>", s_sub))
    story.append(HRFlowable(width="100%", thickness=2, color=UF_BLUE, spaceAfter=12))

    # Score
    sc = metrics['score']
    sc_color = GREEN if sc >= 80 else (HexColor('#F57F17') if sc >= 60 else RED)
    sd = [[
        Paragraph(f'<font size="20" color="{sc_color.hexval()}">{sc}%</font><br/><font size="8" color="{MED.hexval()}">Score</font>', styles['Normal']),
        Paragraph(f'<font size="16" color="{GREEN.hexval()}">{metrics["passed"]}</font><br/><font size="8" color="{MED.hexval()}">Passed</font>', styles['Normal']),
        Paragraph(f'<font size="16" color="{RED.hexval()}">{metrics["failed"]}</font><br/><font size="8" color="{MED.hexval()}">Failed</font>', styles['Normal']),
        Paragraph(f'<font size="16" color="{BLUE.hexval()}">{metrics["manual"]}</font><br/><font size="8" color="{MED.hexval()}">Manual Check</font>', styles['Normal']),
    ]]
    st = Table(sd, colWidths=[1.4*inch, 1.4*inch, 1.4*inch, 1.5*inch])
    st.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT),
        ('TOPPADDING', (0, 0), (-1, -1), 10), ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(st)
    story.append(Spacer(1, 16))

    # Checks by category
    for category, checks in detailed.items():
        cat_failures = sum(1 for c in checks if c['Status'] != 'Passed')
        note = f" ({cat_failures} issue{'s' if cat_failures != 1 else ''})" if cat_failures > 0 else ""
        story.append(Paragraph(f"{category}{note}", s_cat))
        story.append(HRFlowable(width="100%", thickness=0.5, color=UF_BLUE, spaceAfter=6))

        for check in checks:
            status = check['Status']
            color = STATUS_COLORS.get(status, DARK)
            icon = STATUS_ICONS.get(status, ' ')
            weight = 'Helvetica-Bold' if status == 'Failed' else 'Helvetica'

            story.append(Paragraph(
                f'<font color="{color.hexval()}" name="{weight}">[{icon}] {check["Rule"]} - {status}</font>',
                ParagraphStyle('CK', parent=styles['Normal'], fontSize=10, leftIndent=12, spaceAfter=2)))

            if status != 'Passed':
                story.append(Paragraph(check.get('Description', ''),
                    ParagraphStyle('D', parent=styles['Normal'], fontSize=9, textColor=DARK, leftIndent=24, spaceAfter=2)))
                fix_info = FIX_DATABASE.get(check['Rule'])
                if fix_info and status == 'Failed':
                    story.append(Paragraph(f"<b>Fix:</b> {fix_info['fix']}",
                        ParagraphStyle('F', parent=styles['Normal'], fontSize=9, textColor=GREEN, leftIndent=24, spaceAfter=2)))
                    for step in fix_info['steps']:
                        safe = step.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                        story.append(Paragraph(safe,
                            ParagraphStyle('S', parent=styles['Normal'], fontSize=9, textColor=DARK, leftIndent=36, spaceAfter=1)))
                story.append(Spacer(1, 6))
        story.append(Spacer(1, 4))

    # Fix guide
    failures = get_failures(report_data)
    if failures:
        total_time = estimate_total_time(failures)
        story.append(PageBreak())
        story.append(Paragraph("Detailed Fix Guide", s_title))
        story.append(Paragraph("Step-by-step instructions for the newsletter editor to follow in Adobe Acrobat Pro.", s_sub))
        story.append(HRFlowable(width="100%", thickness=2, color=RED, spaceAfter=8))
        story.append(Paragraph(f'<b>Total Estimated Time: {total_time} for {len(failures)} issue(s)</b>',
            ParagraphStyle('TB', parent=styles['Normal'], fontSize=11, textColor=UF_BLUE, spaceAfter=12)))

        for idx, f in enumerate(failures, 1):
            block = []
            block.append(Paragraph(
                f'<font color="{RED.hexval()}">Issue {idx}:</font> '
                f'<font color="{DARK.hexval()}">{f["rule"]}</font> '
                f'<font color="{MED.hexval()}">({f["category"]})</font>',
                ParagraphStyle('IH', parent=styles['Heading3'], fontSize=12, spaceBefore=12, spaceAfter=4)))
            block.append(Paragraph(f'<i>Estimated time: {f["time"]}</i>',
                ParagraphStyle('TE', parent=styles['Normal'], fontSize=10, textColor=BLUE, spaceAfter=4)))
            block.append(Paragraph(f'<b>Problem:</b> {f["description"]}', s_body))
            block.append(Paragraph(f'<b>What to do:</b> {f["fix"]}', s_body))
            block.append(Spacer(1, 4))
            block.append(Paragraph('<b>Steps:</b>', s_body))
            for step in f['steps']:
                safe = step.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                block.append(Paragraph(f'&nbsp;&nbsp;&nbsp;&nbsp;{safe}',
                    ParagraphStyle('SD', parent=styles['Normal'], fontSize=10, textColor=DARK, leftIndent=12, spaceAfter=2)))
            block.append(HRFlowable(width="100%", thickness=0.5, color=LIGHT, spaceBefore=8, spaceAfter=4))
            story.append(KeepTogether(block))

    # Footer
    story.append(Spacer(1, 24))
    story.append(HRFlowable(width="100%", thickness=1, color=UF_BLUE, spaceAfter=8))
    story.append(Paragraph(
        f"Generated by PDF Accessibility Checker v3.0 (Adobe API) | "
        f"Author: Ibraheem Qureshi (IQ) - UF IFAS Florida SART | "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", s_foot))

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter,
        topMargin=0.6*inch, bottomMargin=0.6*inch, leftMargin=0.75*inch, rightMargin=0.75*inch,
        title=f"Accessibility Report - {filename}", author="Ibraheem Qureshi - UF IFAS Florida SART")
    doc.build(story)
    return buf.getvalue()
