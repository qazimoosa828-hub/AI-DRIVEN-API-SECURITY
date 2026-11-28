"""PDF Security Assessment Report Generator using ReportLab."""

import os
from datetime import datetime, timezone
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
from reportlab.lib.units import inch


class PDFReportGenerator:
    """Generates professional, downloadable executive security assessment PDF reports."""

    @classmethod
    def generate_report(
        cls,
        scan_data: dict,
        project_data: dict,
        vulnerabilities: list[dict],
        output_filepath: str,
    ) -> str:
        """Create a PDF report and save it to output_filepath."""
        os.makedirs(os.path.dirname(output_filepath), exist_ok=True)
        doc = SimpleDocTemplate(
            output_filepath,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0f172a"),
            alignment=1,  # Center
            spaceAfter=8,
        )

        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#475569"),
            alignment=1,
            spaceAfter=20,
        )

        h2_style = ParagraphStyle(
            "Heading2Custom",
            parent=styles["Heading2"],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=14,
            spaceAfter=6,
        )

        body_style = ParagraphStyle(
            "BodyCustom",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155"),
        )

        table_header_style = ParagraphStyle(
            "TableHeader",
            parent=styles["Normal"],
            fontSize=9,
            leading=11,
            textColor=colors.white,
            fontName="Helvetica-Bold",
        )

        code_style = ParagraphStyle(
            "CodeBlock",
            parent=styles["Normal"],
            fontName="Courier",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#0f172a"),
            backColor=colors.HexColor("#f1f5f9"),
        )

        elements = []

        # 1. Header Banner
        elements.append(Paragraph("AI-DRIVEN API SECURITY ASSESSMENT REPORT", title_style))
        elements.append(Paragraph(f"Confidential Security Assessment | Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}", subtitle_style))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2563eb"), spaceAfter=15))

        # 2. Executive Summary Table
        elements.append(Paragraph("1. Executive Summary & Scope", h2_style))

        # Count severities
        crit_count = sum(1 for v in vulnerabilities if (v.get("severity") or "").lower() == "critical")
        high_count = sum(1 for v in vulnerabilities if (v.get("severity") or "").lower() == "high")
        med_count = sum(1 for v in vulnerabilities if (v.get("severity") or "").lower() == "medium")
        low_count = sum(1 for v in vulnerabilities if (v.get("severity") or "").lower() == "low")
        total_vulns = len(vulnerabilities)

        # Risk Posture
        if crit_count > 0:
            posture = "CRITICAL RISK - IMMEDIATE REMEDIATION REQUIRED"
            posture_color = colors.HexColor("#ef4444")
        elif high_count > 0:
            posture = "HIGH RISK - REMEDIATE PROMPTLY"
            posture_color = colors.HexColor("#f97316")
        elif med_count > 0:
            posture = "MODERATE RISK"
            posture_color = colors.HexColor("#eab308")
        else:
            posture = "SECURE / ACCEPTABLE"
            posture_color = colors.HexColor("#22c55e")

        summary_data = [
            [Paragraph("Project Name", body_style), Paragraph(f"<b>{project_data.get('name', 'N/A')}</b>", body_style)],
            [Paragraph("Target Base URL", body_style), Paragraph(project_data.get("base_url", "N/A"), body_style)],
            [Paragraph("Scan Name / ID", body_style), Paragraph(f"{scan_data.get('name', 'Scan')} ({scan_data.get('id', '')[:8]}...)", body_style)],
            [Paragraph("Endpoints Assessed", body_style), Paragraph(str(scan_data.get("total_endpoints", 0)), body_style)],
            [Paragraph("Security Tests Executed", body_style), Paragraph(str(scan_data.get("total_tests", 0)), body_style)],
            [Paragraph("Total Vulnerabilities", body_style), Paragraph(f"<b>{total_vulns}</b>", body_style)],
            [Paragraph("Overall Posture", body_style), Paragraph(f"<b><font color='{posture_color.hexval()}'>{posture}</font></b>", body_style)],
        ]

        t_summary = Table(summary_data, colWidths=[2.2 * inch, 5.0 * inch])
        t_summary.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_summary)
        elements.append(Spacer(1, 14))

        # 3. Severity Breakdown
        elements.append(Paragraph("2. Vulnerability Severity Breakdown", h2_style))
        sev_data = [
            [Paragraph("Severity", table_header_style), Paragraph("Count", table_header_style), Paragraph("Percentage", table_header_style)],
            [Paragraph("<font color='#ef4444'><b>Critical</b></font>", body_style), Paragraph(str(crit_count), body_style), Paragraph(f"{crit_count/max(1, total_vulns)*100:.1f}%", body_style)],
            [Paragraph("<font color='#f97316'><b>High</b></font>", body_style), Paragraph(str(high_count), body_style), Paragraph(f"{high_count/max(1, total_vulns)*100:.1f}%", body_style)],
            [Paragraph("<font color='#eab308'><b>Medium</b></font>", body_style), Paragraph(str(med_count), body_style), Paragraph(f"{med_count/max(1, total_vulns)*100:.1f}%", body_style)],
            [Paragraph("<font color='#3b82f6'><b>Low</b></font>", body_style), Paragraph(str(low_count), body_style), Paragraph(f"{low_count/max(1, total_vulns)*100:.1f}%", body_style)],
        ]
        t_sev = Table(sev_data, colWidths=[2.5 * inch, 2.3 * inch, 2.4 * inch])
        t_sev.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_sev)
        elements.append(Spacer(1, 14))

        # 4. Detailed Findings
        elements.append(Paragraph("3. Detailed Vulnerability Findings", h2_style))

        if not vulnerabilities:
            elements.append(Paragraph("No vulnerabilities discovered during this security scan.", body_style))
        else:
            for idx, v in enumerate(vulnerabilities, start=1):
                sev = (v.get("severity") or "low").capitalize()
                sev_color = "#ef4444" if sev == "Critical" else "#f97316" if sev == "High" else "#eab308" if sev == "Medium" else "#3b82f6"

                elements.append(Paragraph(f"<b>Finding {idx}: {v.get('name', 'Vulnerability')}</b>", ParagraphStyle("FTitle", parent=h2_style, fontSize=11, spaceBefore=8, spaceAfter=2)))

                finding_data = [
                    [Paragraph("OWASP Category", body_style), Paragraph(v.get("category", "API"), body_style)],
                    [Paragraph("Severity", body_style), Paragraph(f"<b><font color='{sev_color}'>{sev}</font></b> (Score: {v.get('risk_score', 'N/A')}/10)", body_style)],
                    [Paragraph("Endpoint", body_style), Paragraph(f"<code>{v.get('endpoint_method', '')} {v.get('endpoint_path', '')}</code>", body_style)],
                    [Paragraph("Description", body_style), Paragraph(v.get("description", "No description"), body_style)],
                    [Paragraph("Impact", body_style), Paragraph(v.get("impact", "Potential unauthorized access or compromise"), body_style)],
                    [Paragraph("Remediation", body_style), Paragraph(v.get("remediation", "Apply validation and authorization controls"), body_style)],
                ]

                # Evidence snippet
                ev = v.get("evidence_summary", "")
                if ev:
                    finding_data.append([Paragraph("Evidence", body_style), Paragraph(f"<font face='Courier' size='7'>{ev[:300]}</font>", code_style)])

                t_find = Table(finding_data, colWidths=[1.8 * inch, 5.4 * inch])
                t_find.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 3),
                ]))
                elements.append(t_find)
                elements.append(Spacer(1, 8))

        # 5. Conclusion & Methodology
        elements.append(Spacer(1, 10))
        elements.append(Paragraph("4. Methodology & Disclaimer", h2_style))
        elements.append(Paragraph(
            "This assessment was performed using the AI-Driven API Security Assessment System combining automated "
            "controlled HTTP testing against the OWASP API Security Top 10:2023 with Google Gemini AI contextual analysis. "
            "All findings are supported by actual request/response artifacts. Tests are non-destructive and scoped strictly "
            "to authorized targets.",
            body_style,
        ))

        doc.build(elements)
        return output_filepath
