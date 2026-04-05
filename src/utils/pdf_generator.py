import io
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
from reportlab.platypus.flowables import HRFlowable

import plotly.graph_objects as go

from src.domain.models import SupplierReport

def format_currency(value: float, currency: str = "EUR") -> str:
    if value == 0:
        return "N/A"
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        formatted = f"{value / 1_000_000_000:.1f}B"
    elif abs_val >= 1_000_000:
        formatted = f"{value / 1_000_000:.1f}M"
    elif abs_val >= 1_000:
        formatted = f"{value / 1_000:.1f}K"
    else:
        formatted = f"{value:.2f}"
    
    # Add currency symbol loosely
    sym = "€" if currency == "EUR" else ("$" if currency == "USD" else currency + " ")
    return f"{sym}{formatted}"

def create_radar_chart(report: SupplierReport) -> BytesIO:
    categories = ['Financial', 'Operational', 'Reputational', 'Compliance', 'Geopolitical', 'Cyber']
    
    # We close the polygon by appending the first value to the end
    rp = report.riskProfile
    scores = [
        rp.financial.score,
        rp.operational.score,
        rp.reputational.score,
        rp.compliance.score,
        rp.geopolitical.score,
        rp.cyber.score,
    ]
    scores.append(scores[0])
    categories_plot = categories + [categories[0]]
    
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=scores,
        theta=categories_plot,
        fill='toself',
        name='Risk Score',
        line=dict(color='#2563eb'), # Corporate blue
        fillcolor='rgba(37, 99, 235, 0.2)'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1]
            )
        ),
        showlegend=False,
        margin=dict(l=40, r=40, t=20, b=20),
        width=500,
        height=400
    )
    
    img_bytes = fig.to_image(format="png", engine="kaleido")
    return BytesIO(img_bytes)

def generate_supplier_pdf(report: SupplierReport) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=40, 
        leftMargin=40, 
        topMargin=40, 
        bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1e40af'), # Deep blue
        spaceAfter=12
    )
    
    subtitle_style = ParagraphStyle(
        'SubtitleStyle',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.HexColor('#4b5563'),
        spaceAfter=20
    )
    
    heading_style = ParagraphStyle(
        'HeadingStyle',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#1e3a8a'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    normal_style = styles['Normal']
    
    elements = []
    
    # Header
    elements.append(Paragraph("<b>NormalizeFS</b> | Procurement Intelligence", subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e5e7eb'), spaceAfter=20))
    
    # Report Title
    elements.append(Paragraph(f"Supplier Risk Report: {report.name}", title_style))
    if report.parentName and report.parentName != report.name:
        elements.append(Paragraph(f"Parent Entity: {report.parentName}", subtitle_style))
    
    elements.append(Paragraph(f"<b>Category:</b> {report.category.title() if report.category else 'N/A'}", normal_style))
    address_parts = [p for p in [report.street, report.city, report.countryName or report.country] if p]
    elements.append(Paragraph(f"<b>Address:</b> {', '.join(address_parts) or 'N/A'}", normal_style))
    if report.websiteUrl:
        elements.append(Paragraph(f"<b>Website:</b> {report.websiteUrl}", normal_style))
    if report.phone:
        elements.append(Paragraph(f"<b>Phone:</b> {report.phone}", normal_style))
    elements.append(Spacer(1, 20))
    
    # Overall Risk
    risk_label = report.riskProfile.overallLabel.upper()
    color_map = {
        "LOW": "#22c55e",
        "MEDIUM": "#eab308",
        "HIGH": "#f97316",
        "CRITICAL": "#ef4444"
    }
    risk_color = colors.HexColor(color_map.get(risk_label, "#9ca3af"))
    
    risk_summary_data = [
        ["Overall Risk Score:", f"{report.riskProfile.overall:.2f}"],
        ["Risk Severity:", risk_label]
    ]
    
    risk_table = Table(risk_summary_data, colWidths=[150, 300], hAlign='LEFT')
    risk_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (1, 1), (1, 1), risk_color),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(risk_table)
    elements.append(Spacer(1, 20))
    
    # Financial Summary
    if getattr(report, "financialMetrics", None) and report.financialMetrics.ticker:
        elements.append(Paragraph("Financial Summary (Converted to EUR)", heading_style))
        fm = report.financialMetrics
        fin_data = [
            ["Financial Metric", "Value", "Financial Metric", "Value"],
            ["Ticker Symbol", fm.ticker, "Total Revenue", format_currency(fm.total_revenue, fm.currency)],
            ["Current Price", format_currency(fm.price, fm.currency) + f" ({fm.change:+.2f}%)", "EBIT", format_currency(fm.ebit, fm.currency)],
            ["Market Cap", format_currency(fm.market_cap, fm.currency), "Total Assets", format_currency(fm.total_assets, fm.currency)],
            ["Currency", fm.currency, "Total Liabilities", format_currency(fm.total_liabilities, fm.currency)]
        ]
        
        fin_table = Table(fin_data, colWidths=[110, 100, 110, 100], hAlign='LEFT')
        fin_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1f2937')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 1), (2, -1), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb')),
        ]))
        elements.append(fin_table)
        elements.append(Spacer(1, 20))
    
    # Plotly Radar Chart
    elements.append(Paragraph("Risk Dimensions Profile", heading_style))
    try:
        chart_io = create_radar_chart(report)
        chart_img = Image(chart_io, width=250, height=200)
        chart_img.hAlign = 'LEFT'
        elements.append(chart_img)
    except Exception as e:
        print(f"Error generating chart for PDF: {e}")
        elements.append(Paragraph("<i>Chart could not be generated.</i>", normal_style))
        
    elements.append(Spacer(1, 20))
    
    # Dimensions Table
    elements.append(Paragraph("Dimension Details", heading_style))
    dim_data = [["Dimension", "Score", "Confidence", "Trend"]]
    
    rp = report.riskProfile
    dims = [
        ("Financial", rp.financial),
        ("Operational", rp.operational),
        ("Reputational", rp.reputational),
        ("Compliance", rp.compliance),
        ("Geopolitical", rp.geopolitical),
        ("Cyber", rp.cyber)
    ]
    
    for name, d in dims:
        dim_data.append([
            name,
            f"{d.score:.2f}",
            f"{d.confidence:.2f}",
            d.trend.title()
        ])
        
    dim_table = Table(dim_data, colWidths=[120, 100, 100, 100], hAlign='LEFT')
    dim_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f3f4f6')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#1f2937')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e5e7eb')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9fafb')])
    ]))
    elements.append(dim_table)
    elements.append(Spacer(1, 30))
    
    # Recent Signals
    if report.signals:
        elements.append(Paragraph("Recent Intelligence Signals", heading_style))
        sorted_signals = sorted(report.signals, key=lambda s: s.date or "", reverse=True)[:5]
        
        for sig in sorted_signals:
            header_text = f"<b>{sig.date} | {sig.category.title()} Risk ({sig.severity.title()})</b>"
            elements.append(Paragraph(header_text, normal_style))
            elements.append(Paragraph(sig.title, normal_style))
            elements.append(Spacer(1, 10))
            
    # Contact Info Footer
    elements.append(Spacer(1, 40))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e5e7eb'), spaceAfter=10))
    
    contact_style = ParagraphStyle(
        'ContactStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#6b7280'),
        alignment=1 # Center
    )
    elements.append(Paragraph("<b>CONFIDENTIAL - INITIAL RISK ASSESSMENT</b>", contact_style))
    elements.append(Paragraph("NormalizeFS Procurement Intelligence Team", contact_style))
    elements.append(Paragraph("Email: procurement-risk@normalizefs.com | Phone: +1 (800) 555-0199", contact_style))
    elements.append(Paragraph("Splaiul Independenţei nr. 313, sector 6, Bucureşti, ROMANIA", contact_style))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    
    return pdf_bytes
