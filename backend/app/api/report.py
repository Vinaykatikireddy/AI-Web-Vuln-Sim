from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from database import get_db
from models import base
from schemas import report as report_schemas
from services.report_generator import ReportGenerator
from core import security
from typing import Any, Dict, List, Optional
import html as html_lib
import json
import logging
import textwrap

router = APIRouter()

logger = logging.getLogger(__name__)

report_generator = ReportGenerator()

_RISK_SCORES = {"critical": 95, "high": 75, "medium": 50, "low": 25}


def _coerce_report_content(report: base.Report) -> Dict[str, Any]:
    if not report.content:
        return {}
    try:
        parsed = json.loads(report.content)
    except (json.JSONDecodeError, TypeError):
        return {"raw_content": str(report.content)}
    if isinstance(parsed, dict):
        return parsed
    return {"raw_content": parsed}


def _as_list(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _normalize_findings(content: Dict[str, Any]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for item in _as_list(content.get("findings")):
        if not isinstance(item, dict):
            continue

        evidence = item.get("poc_evidence")
        if not isinstance(evidence, dict):
            legacy = _as_list(item.get("evidence"))
            if legacy and isinstance(legacy[0], dict):
                evidence = {
                    "log_id": None,
                    "request": legacy[0].get("request", ""),
                    "response_excerpt": legacy[0].get("response", ""),
                    "observation": legacy[0].get("payload", ""),
                }
            else:
                evidence = {}

        findings.append(
            {
                "title": item.get("title")
                or item.get("vulnerability_type")
                or "Security Finding",
                "vulnerability_type": item.get("vulnerability_type") or "",
                "endpoint": item.get("endpoint") or "",
                "risk_level": str(item.get("risk_level") or "low").lower(),
                "technical_explanation": item.get("technical_explanation") or "",
                "example_exploitation": item.get("example_exploitation") or "",
                "prevention": item.get("prevention") or "",
                "secure_code_recommendation": item.get("secure_code_recommendation") or "",
                "poc_evidence": evidence,
            }
        )
    return findings


def _risk_score(content: Dict[str, Any], findings: List[Dict[str, Any]]) -> int:
    score = content.get("risk_score")
    if isinstance(score, (int, float)):
        return max(0, min(100, int(score)))

    overall = str(content.get("overall_risk") or "").lower()
    if overall in _RISK_SCORES:
        return _RISK_SCORES[overall]

    return max(
        (_RISK_SCORES.get(str(f.get("risk_level", "")).lower(), 0) for f in findings),
        default=0,
    )


def _executive_summary(
    content: Dict[str, Any], lab_name: str, findings: List[Dict[str, Any]]
) -> str:
    summary = content.get("executive_summary")
    if isinstance(summary, str) and summary.strip():
        return summary.strip()
    return (
        f"Security assessment of {lab_name} identified {len(findings)} "
        f"verified finding(s)."
    )


def _recommendations(content: Dict[str, Any]) -> List[str]:
    items: List[str] = []
    recommendations = content.get("ai_recommendations")
    if isinstance(recommendations, list):
        items.extend(str(r).strip() for r in recommendations if str(r).strip())
    elif isinstance(recommendations, str):
        items.extend(
            part.strip() for part in recommendations.split("\n\n") if part.strip()
        )

    ongoing = content.get("ongoing_recommendations")
    if isinstance(ongoing, list):
        items.extend(str(r).strip() for r in ongoing if str(r).strip())

    if not items:
        items.append(
            "Continue periodic security testing and input validation reviews."
        )
    return items


def _render_report_html(
    report: base.Report,
    scan: base.Scan,
    content: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> str:
    lab_name = scan.lab.name if scan and scan.lab else "Target application"
    summary = _executive_summary(content, lab_name, findings)
    score = _risk_score(content, findings)
    recommendations = _recommendations(content)

    def esc(value: Any) -> str:
        return html_lib.escape(str(value or "")).replace("\n", "<br>")

    def esc_pre(value: Any) -> str:
        return html_lib.escape(str(value or ""))

    finding_html = []
    if not findings:
        finding_html.append(
            "<p class=\"empty\">No verified vulnerabilities were recorded during this run.</p>"
        )

    for index, finding in enumerate(findings, 1):
        evidence = finding.get("poc_evidence") or {}
        evidence_html = ""
        if evidence:
            evidence_html = (
                "<h4>Proof-of-Concept Evidence</h4>"
                f"<p><strong>Log:</strong> {esc(evidence.get('log_id') or 'N/A')}</p>"
                f"<p><strong>Request:</strong></p><pre>{esc_pre(evidence.get('request'))}</pre>"
                f"<p><strong>Response excerpt:</strong></p><pre>{esc_pre(evidence.get('response_excerpt'))}</pre>"
            )
            if evidence.get("observation"):
                evidence_html += (
                    f"<p><strong>Observation:</strong> {esc(evidence.get('observation'))}</p>"
                )

        endpoint_html = (
            f"<code>{esc(finding['endpoint'])}</code>"
            if finding.get("endpoint")
            else ""
        )
        type_html = (
            f"<p><strong>Type:</strong> {esc(finding['vulnerability_type'])}</p>"
            if finding.get("vulnerability_type")
            else ""
        )

        finding_html.append(
            f"""
            <section class="finding risk-{esc(finding['risk_level'])}">
              <h3>{index}. {esc(finding['title'])}</h3>
              <p><span class="badge">{esc(finding['risk_level']).upper()}</span>
                 {endpoint_html}</p>
              {type_html}
              <h4>Technical Explanation</h4>
              <p>{esc(finding['technical_explanation'])}</p>
              <h4>Example Exploitation</h4>
              <p>{esc(finding['example_exploitation'])}</p>
              {evidence_html}
              <h4>Remediation &amp; Prevention</h4>
              <p>{esc(finding['prevention'])}</p>
              <h4>Secure Code Recommendation</h4>
              <pre>{esc_pre(finding['secure_code_recommendation'])}</pre>
            </section>
            """
        )

    recommendation_html = "".join(
        f"<li>{esc(item)}</li>" for item in recommendations
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Security Assessment Report - {esc(lab_name)}</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
         margin: 0; padding: 32px; background: #f5f7fa; color: #1f2937; line-height: 1.6; }}
  .container {{ max-width: 960px; margin: 0 auto; background: #fff; padding: 40px;
                border-radius: 10px; box-shadow: 0 2px 12px rgba(0,0,0,.08); }}
  h1 {{ margin: 0 0 4px; color: #111827; }}
  .meta {{ color: #6b7280; margin-bottom: 28px; }}
  h2 {{ margin-top: 32px; padding-bottom: 8px; border-bottom: 1px solid #e5e7eb; color: #111827; }}
  h3 {{ margin-bottom: 6px; color: #111827; }}
  h4 {{ margin: 18px 0 6px; color: #374151; }}
  .summary {{ background: #f9fafb; border-left: 4px solid #2563eb; padding: 16px 20px;
              border-radius: 0 8px 8px 0; }}
  .score {{ font-size: 2rem; font-weight: 700; color: #111827; }}
  .finding {{ border: 1px solid #e5e7eb; border-left: 4px solid #6b7280; padding: 18px 20px;
              border-radius: 8px; margin: 18px 0; }}
  .risk-critical {{ border-left-color: #dc2626; }}
  .risk-high {{ border-left-color: #ea580c; }}
  .risk-medium {{ border-left-color: #d97706; }}
  .risk-low {{ border-left-color: #16a34a; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: .75rem;
            font-weight: 700; background: #e5e7eb; color: #374151; }}
  pre {{ background: #f3f4f6; border: 1px solid #e5e7eb; border-radius: 6px; padding: 12px;
         white-space: pre-wrap; word-break: break-word; font-family: Consolas, monospace;
         font-size: .82rem; overflow-x: auto; }}
  code {{ background: #f3f4f6; padding: 1px 5px; border-radius: 4px;
          font-family: Consolas, monospace; font-size: .85em; }}
  ul {{ padding-left: 20px; }}
  .empty {{ color: #6b7280; font-style: italic; }}
  footer {{ margin-top: 40px; padding-top: 16px; border-top: 1px solid #e5e7eb;
            color: #9ca3af; font-size: .8rem; text-align: center; }}
</style>
</head>
<body>
  <div class="container">
    <h1>Security Assessment Report</h1>
    <p class="meta">Assessment of <strong>{esc(lab_name)}</strong> · Generated
       {esc(report.generated_at.strftime('%B %d, %Y at %H:%M:%S') if report.generated_at else '')}</p>

    <div class="summary">
      <h2 style="margin-top:0;border:0;padding:0">Executive Summary</h2>
      <p>{esc(summary)}</p>
      <p>Risk Score: <span class="score">{score}/100</span></p>
      <p>Findings: <strong>{len(findings)}</strong></p>
    </div>

    <h2>Findings</h2>
    {''.join(finding_html)}

    <h2>AI Recommendations</h2>
    <ul>{recommendation_html}</ul>

    <footer>Generated by the AI-Powered Web Application Attack Simulation Platform</footer>
  </div>
</body>
</html>"""


def _render_report_markdown(
    report: base.Report,
    scan: base.Scan,
    content: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> str:
    lab_name = scan.lab.name if scan and scan.lab else "Target application"
    summary = _executive_summary(content, lab_name, findings)
    score = _risk_score(content, findings)
    recommendations = _recommendations(content)

    lines = [
        "# Security Assessment Report",
        "",
        f"**Assessment of:** {lab_name}",
        f"**Generated:** {report.generated_at.strftime('%B %d, %Y at %H:%M:%S') if report.generated_at else ''}",
        "",
        "## Executive Summary",
        "",
        summary,
        "",
        f"**Risk Score:** {score}/100",
        "",
        f"**Findings:** {len(findings)}",
        "",
        "## Findings",
        "",
    ]

    if not findings:
        lines.append("No verified vulnerabilities were recorded during this run.")
        lines.append("")

    for index, finding in enumerate(findings, 1):
        lines.extend(
            [
                f"### {index}. {finding['title']}",
                "",
                f"- **Risk level:** {str(finding['risk_level']).upper()}",
            ]
        )
        if finding.get("vulnerability_type"):
            lines.append(f"- **Type:** {finding['vulnerability_type']}")
        if finding.get("endpoint"):
            lines.append(f"- **Endpoint:** `{finding['endpoint']}`")
        lines.extend(
            [
                "",
                "#### Technical Explanation",
                "",
                finding["technical_explanation"] or "N/A",
                "",
                "#### Example Exploitation",
                "",
                finding["example_exploitation"] or "N/A",
                "",
            ]
        )

        evidence = finding.get("poc_evidence") or {}
        if evidence:
            lines.extend(
                [
                    "#### Proof-of-Concept Evidence",
                    "",
                    f"**Log:** {evidence.get('log_id') or 'N/A'}",
                    "",
                    "```http",
                    str(evidence.get("request") or "N/A"),
                    "```",
                    "",
                    "**Response excerpt:**",
                    "",
                    "```",
                    str(evidence.get("response_excerpt") or "N/A"),
                    "```",
                    "",
                ]
            )
            if evidence.get("observation"):
                lines.extend(
                    [f"**Observation:** {evidence['observation']}", ""]
                )

        lines.extend(
            [
                "#### Remediation & Prevention",
                "",
                finding["prevention"] or "N/A",
                "",
                "#### Secure Code Recommendation",
                "",
                "```",
                finding["secure_code_recommendation"] or "N/A",
                "```",
                "",
            ]
        )

    lines.extend(["## AI Recommendations", ""])
    lines.extend(f"- {item}" for item in recommendations)
    lines.append("")

    return "\n".join(lines)


def _render_report_plain_text(
    report: base.Report,
    scan: base.Scan,
    content: Dict[str, Any],
    findings: List[Dict[str, Any]],
) -> List[str]:
    lab_name = scan.lab.name if scan and scan.lab else "Target application"
    summary = _executive_summary(content, lab_name, findings)
    score = _risk_score(content, findings)
    recommendations = _recommendations(content)

    lines = [
        "SECURITY ASSESSMENT REPORT",
        "=" * 60,
        f"Assessment of: {lab_name}",
        f"Generated: {report.generated_at.strftime('%B %d, %Y at %H:%M:%S') if report.generated_at else ''}",
        "",
        "EXECUTIVE SUMMARY",
        "-" * 60,
        summary,
        f"Risk Score: {score}/100",
        f"Findings: {len(findings)}",
        "",
        "FINDINGS",
        "-" * 60,
    ]

    if not findings:
        lines.append("No verified vulnerabilities were recorded during this run.")
        lines.append("")

    for index, finding in enumerate(findings, 1):
        lines.extend(
            [
                f"{index}. {finding['title']} [{str(finding['risk_level']).upper()}]",
                f"   Type: {finding['vulnerability_type'] or 'N/A'}",
                f"   Endpoint: {finding['endpoint'] or 'N/A'}",
                f"   Technical explanation: {finding['technical_explanation'] or 'N/A'}",
                f"   Example exploitation: {finding['example_exploitation'] or 'N/A'}",
            ]
        )
        evidence = finding.get("poc_evidence") or {}
        if evidence:
            lines.extend(
                [
                    f"   Log: {evidence.get('log_id') or 'N/A'}",
                    f"   Request: {evidence.get('request') or 'N/A'}",
                    f"   Response excerpt: {evidence.get('response_excerpt') or 'N/A'}",
                ]
            )
            if evidence.get("observation"):
                lines.append(f"   Observation: {evidence['observation']}")
        lines.extend(
            [
                f"   Remediation: {finding['prevention'] or 'N/A'}",
                f"   Secure code: {finding['secure_code_recommendation'] or 'N/A'}",
                "",
            ]
        )

    lines.extend(["AI RECOMMENDATIONS", "-" * 60])
    lines.extend(f"- {item}" for item in recommendations)
    lines.extend(
        [
            "",
            "Generated by the AI-Powered Web Application Attack Simulation Platform",
        ]
    )
    return lines


def _wrap_pdf_lines(lines: List[str], width: int = 92) -> List[str]:
    wrapped: List[str] = []
    for line in lines:
        if not line:
            wrapped.append("")
            continue
        wrapped.extend(
            textwrap.wrap(
                line,
                width=width,
                replace_whitespace=False,
                drop_whitespace=False,
            )
            or [""]
        )
    return wrapped


def _build_text_pdf(lines: List[str]) -> bytes:
    """Create a minimal, standards-compliant PDF without native dependencies."""
    wrapped = _wrap_pdf_lines(lines)
    page_size = 54
    pages = [
        wrapped[i : i + page_size] for i in range(0, len(wrapped), page_size)
    ] or [[]]

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: Dict[int, int] = {}

    def add_object(number: int, body: bytes) -> None:
        offsets[number] = len(out)
        out.extend(f"{number} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    def pdf_escape(text: str) -> str:
        return (
            text.replace("\\", "\\\\")
            .replace("(", "\\(")
            .replace(")", "\\)")
        )

    add_object(1, b"<< /Type /Catalog /Pages 2 0 R >>")

    kid_refs = " ".join(f"{4 + 2 * i} 0 R" for i in range(len(pages)))
    add_object(
        2,
        f"<< /Type /Pages /Kids [{kid_refs}] /Count {len(pages)} >>".encode("ascii"),
    )
    add_object(
        3,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    )

    for index, page_lines in enumerate(pages):
        page_number = 4 + 2 * index
        content_number = page_number + 1
        page_body = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> "
            f"/Contents {content_number} 0 R >>"
        )
        add_object(page_number, page_body.encode("ascii"))

        operations = ["BT", "/F1 10 Tf", "50 752 Td", "13 TL"]
        for line in page_lines:
            operations.append(f"({pdf_escape(line)}) Tj")
            operations.append("T*")
        operations.append("ET")
        stream = "\n".join(operations).encode("cp1252", "replace")
        add_object(
            content_number,
            b"<< /Length "
            + str(len(stream)).encode("ascii")
            + b" >>\nstream\n"
            + stream
            + b"\nendstream",
        )

    xref_offset = len(out)
    max_object = 3 + 2 * len(pages)
    out.extend(f"xref\n0 {max_object + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for number in range(1, max_object + 1):
        out.extend(f"{offsets[number]:010d} 00000 n \n".encode("ascii"))
    out.extend(
        (
            f"trailer\n<< /Size {max_object + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)


def _render_report_pdf(html_document: str, plain_lines: List[str]) -> bytes:
    try:
        # Imported lazily: WeasyPrint needs native GTK/Pango libraries.
        from weasyprint import HTML

        return HTML(string=html_document).write_pdf()
    except Exception as exc:  # pragma: no cover - environment dependent
        logger.warning(
            "WeasyPrint PDF rendering unavailable (%s); using built-in writer", exc
        )
        return _build_text_pdf(plain_lines)


def _download_headers(report_id: int, extension: str) -> Dict[str, str]:
    return {
        "Content-Disposition": (
            f'attachment; filename="report-{report_id}.{extension}"'
        ),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": "no-store",
    }


def _build_report_download(
    report: base.Report, scan: base.Scan, requested_format: str
) -> Response:
    normalized_format = (requested_format or "html").lower()
    if normalized_format == "md":
        normalized_format = "markdown"
    if normalized_format not in {"html", "markdown", "pdf"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid format. Valid formats: html, markdown, pdf",
        )

    content = _coerce_report_content(report)
    findings = _normalize_findings(content)

    if normalized_format == "html":
        body = _render_report_html(report, scan, content, findings)
        return Response(
            content=body,
            media_type="text/html; charset=utf-8",
            headers=_download_headers(report.id, "html"),
        )

    if normalized_format == "markdown":
        body = _render_report_markdown(report, scan, content, findings)
        return Response(
            content=body,
            media_type="text/markdown; charset=utf-8",
            headers=_download_headers(report.id, "md"),
        )

    html_document = _render_report_html(report, scan, content, findings)
    plain_lines = _render_report_plain_text(report, scan, content, findings)
    pdf_bytes = _render_report_pdf(html_document, plain_lines)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers=_download_headers(report.id, "pdf"),
    )


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: int,
    format: str = "html",
    db: Session = Depends(get_db),
    current_user: base.User = Depends(security.get_current_active_user),
):
    """Render the stored report as a real downloadable HTML, Markdown or PDF file."""
    report = db.query(base.Report).filter(base.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Not authorized to download this report"
        )

    scan = db.query(base.Scan).filter(base.Scan.id == report.scan_id).first()
    return _build_report_download(report, scan, format)


@router.get("/reports/{report_id}", response_model=report_schemas.ReportDetail)
def get_report(report_id: int, format: Optional[str] = None, db: Session = Depends(get_db), current_user: base.User = Depends(security.get_current_active_user)):
    report = db.query(base.Report).filter(base.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if report.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to view this report"
        )

    # Backwards compatibility: older frontends requested downloads from this
    # endpoint by adding ?format=html|markdown|pdf.
    if format:
        scan = db.query(base.Scan).filter(base.Scan.id == report.scan_id).first()
        return _build_report_download(report, scan, format)

    # Load scan and user data
    scan = db.query(base.Scan).filter(base.Scan.id == report.scan_id).first()
    user = db.query(base.User).filter(base.User.id == report.user_id).first()

    # Parse content if it's JSON
    try:
        content_data = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        content_data = report.content

    return {
        "id": report.id,
        "scan_id": report.scan_id,
        "user_id": report.user_id,
        "content": content_data,
        "format": report.format,
        "generated_at": report.generated_at,
        "status": report.status,
        "scan": {
            "id": scan.id,
            "lab_id": scan.lab_id,
            "attack_type": scan.attack_type,
            "status": scan.status,
            "created_at": scan.created_at
        } if scan else {},
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "created_at": user.created_at
        } if user else {}
    }


@router.get("/reports", response_model=list[report_schemas.ReportOut])
def get_reports(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: base.User = Depends(security.get_current_active_user)):
    return db.query(base.Report).filter(base.Report.user_id == current_user.id).offset(skip).limit(limit).all()


@router.get("/reports/scan/{scan_id}", response_model=list[report_schemas.ReportOut])
def get_reports_by_scan(scan_id: int, db: Session = Depends(get_db), current_user: base.User = Depends(security.get_current_active_user)):
    # Verify scan belongs to current user
    scan = db.query(base.Scan).filter(base.Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to view reports for this scan"
        )

    return db.query(base.Report).filter(base.Report.scan_id == scan_id).all()


@router.post("/reports/generate", response_model=Dict[str, Any])
def generate_report(request: Dict[str, Any], db: Session = Depends(get_db), current_user: base.User = Depends(security.get_current_active_user)):
    scan_id = request.get("scan_id")
    format_type = request.get("format", "html")

    # Verify scan exists and belongs to user
    scan = db.query(base.Scan).filter(base.Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to generate report for this scan"
        )

    # Validate format
    valid_formats = ["html", "markdown", "pdf"]
    if format_type not in valid_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Valid formats: {', '.join(valid_formats)}"
        )

    # Generate report
    result = report_generator.generate_report(scan_id, format_type, db)
    return result


@router.post("/reports/generate/{scan_id}", response_model=Dict[str, Any])
def generate_report_by_scan_id(scan_id: int, format_type: str = "html", db: Session = Depends(get_db), current_user: base.User = Depends(security.get_current_active_user)):
    # Verify scan exists and belongs to user
    scan = db.query(base.Scan).filter(base.Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")

    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to generate report for this scan"
        )

    # Validate format
    valid_formats = ["html", "markdown", "pdf"]
    if format_type not in valid_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid format. Valid formats: {', '.join(valid_formats)}"
        )

    # Generate report
    result = report_generator.generate_report(scan_id, format_type, db)
    return result
