import io
import base64
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """
    Canvas to calculate total pages dynamically and add page numbers/footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        
        # Draw header
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(54, 750, "AETHERFLOW R&D ANALYTICS REPORT")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 742, letter[0] - 54, 742)
        
        # Draw footer
        self.line(54, 54, letter[0] - 54, 54)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(54, 40, "Confidential - R&D Analytical Workgroup")
        
        page_num_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 54, 40, page_num_str)
        self.restoreState()


def build_pdf_report(title, metadata, summary_text, table_headers, table_rows, chart_base64_list=None):
    """
    Creates a PDF report structure.
    chart_base64_list: List of base64 PNG strings representing charts.
    Returns: Bytes of the generated PDF.
    """
    buffer = io.BytesIO()
    
    # 54pt margins = 0.75 in
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=72,
        bottomMargin=72
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=15
    )
    
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=12,
        spaceAfter=8,
        keepWithNext=True
    )
    
    meta_label_style = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569")
    )
    
    meta_val_style = ParagraphStyle(
        'MetaVal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#1E293B")
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceAfter=10
    )
    
    th_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )
    
    td_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor("#1E293B")
    )
    
    story = []
    
    # Title
    story.append(Spacer(1, 10))
    story.append(Paragraph(title, title_style))
    
    # Accent Bar
    bar_data = [['']]
    bar_table = Table(bar_data, colWidths=[letter[0] - 108], rowHeights=[4])
    bar_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#0D9488")), # Teal accent bar
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(bar_table)
    story.append(Spacer(1, 15))
    
    # Metadata Box
    meta_data = []
    # Reshape metadata dictionary into columns for ReportLab table
    meta_items = list(metadata.items())
    for idx in range(0, len(meta_items), 2):
        row = []
        # Item 1
        label1, val1 = meta_items[idx]
        row.extend([Paragraph(label1, meta_label_style), Paragraph(str(val1), meta_val_style)])
        
        # Item 2
        if idx + 1 < len(meta_items):
            label2, val2 = meta_items[idx + 1]
            row.extend([Paragraph(label2, meta_label_style), Paragraph(str(val2), meta_val_style)])
        else:
            row.extend(['', ''])
        meta_data.append(row)
        
    meta_table = Table(meta_data, colWidths=[1.2*inch, 2.0*inch, 1.2*inch, 2.0*inch])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#F1F5F9")),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 15))
    
    # Summary/Context
    if summary_text:
        story.append(Paragraph("Executive Summary", h1_style))
        story.append(Paragraph(summary_text, body_style))
        story.append(Spacer(1, 10))
        
    # Embed Charts
    if chart_base64_list:
        story.append(Paragraph("Visual Analysis", h1_style))
        for cb64 in chart_base64_list:
            if cb64:
                try:
                    # Strip headers if present
                    if ',' in cb64:
                        cb64 = cb64.split(',')[1]
                    img_bytes = base64.b64decode(cb64)
                    img_io = io.BytesIO(img_bytes)
                    
                    # Target size: width = 6.5 inches (468 points)
                    # Let's keep aspect ratio ~ 1.8:1, height = 3.6 inches (260 points)
                    chart_img = Image(img_io, width=6.5*inch, height=3.6*inch)
                    chart_img.hAlign = 'CENTER'
                    
                    # Wrap image in Table to apply borders/shadow styles
                    img_table = Table([[chart_img]], colWidths=[6.5*inch])
                    img_table.setStyle(TableStyle([
                        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
                        ('BACKGROUND', (0,0), (-1,-1), colors.white),
                        ('TOPPADDING', (0,0), (-1,-1), 5),
                        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                    ]))
                    
                    story.append(KeepTogether([
                        img_table,
                        Spacer(1, 15)
                    ]))
                except Exception as ex:
                    story.append(Paragraph(f"<i>Error loading chart visualization: {ex}</i>", body_style))
                    
    # Summary Statistics / Numerical Results Table
    if table_headers and table_rows:
        story.append(Paragraph("Statistical Reporting", h1_style))
        
        # Convert raw strings to Paragraph flowables for cell wrapping
        hdr_flowables = [Paragraph(h, th_style) for h in table_headers]
        tbl_data = [hdr_flowables]
        
        for r in table_rows:
            tbl_data.append([Paragraph(str(cell), td_style) for cell in r])
            
        # Dynamically set column widths to fill the space
        usable_width = letter[0] - 108 # 504 points
        col_width = usable_width / len(table_headers)
        
        stats_table = Table(tbl_data, colWidths=[col_width]*len(table_headers))
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E3A8A")), # Navy Header
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]), # Alternating rows
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ]))
        
        story.append(KeepTogether([
            stats_table,
            Spacer(1, 20)
        ]))
        
    # Sign-off/Signature block
    sig_data = [
        [Paragraph("<b>Prepared By:</b>", meta_label_style), Paragraph("<b>Approved By:</b>", meta_label_style)],
        ["", ""],  # Spacer for signatures
        [Paragraph("_____________________________<br/>Analyst Signature", meta_val_style), 
         Paragraph("_____________________________<br/>Reviewer Signature", meta_val_style)]
    ]
    sig_table = Table(sig_data, colWidths=[3.25*inch, 3.25*inch])
    sig_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
        ('BOTTOMPADDING', (0,1), (-1,1), 40), # Space for manual signature
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    
    story.append(KeepTogether([
        Spacer(1, 15),
        sig_table
    ]))

    doc.build(story, canvasmaker=NumberedCanvas)
    buffer.seek(0)
    return buffer.getvalue()
