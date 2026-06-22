from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
import io
from utils.database import get_connection

def generate_invoice_pdf(order_id):
    conn = get_connection()
    c = conn.cursor()

    # Get order details
    c.execute('''SELECT o.*, cu.name as customer_name, cu.address, cu.city, cu.state,
                        cu.pincode, cu.phone, cu.email, cu.gst_number,
                        u.full_name as created_by_name,
                        i.invoice_number, i.invoice_date, i.due_date
                 FROM orders o
                 JOIN customers cu ON o.customer_id = cu.id
                 LEFT JOIN users u ON o.created_by = u.id
                 LEFT JOIN invoices i ON i.order_id = o.id
                 WHERE o.id = ?''', (order_id,))
    order = c.fetchone()

    if not order:
        conn.close()
        return None

    # Get order items
    c.execute('''SELECT oi.*, p.name as product_name, p.code, p.isbn
                 FROM order_items oi
                 JOIN products p ON oi.product_id = p.id
                 WHERE oi.order_id = ?''', (order_id,))
    items = c.fetchall()
    conn.close()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm,
                            leftMargin=15*mm, rightMargin=15*mm)
    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle('Title', parent=styles['Normal'],
                                  fontSize=22, fontName='Helvetica-Bold',
                                  textColor=colors.HexColor('#1a237e'), alignment=TA_CENTER)
    subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                     fontSize=9, textColor=colors.grey, alignment=TA_CENTER)
    heading_style = ParagraphStyle('Heading', parent=styles['Normal'],
                                    fontSize=11, fontName='Helvetica-Bold',
                                    textColor=colors.HexColor('#1a237e'))
    normal_small = ParagraphStyle('Small', parent=styles['Normal'], fontSize=9)
    right_align = ParagraphStyle('Right', parent=styles['Normal'], fontSize=9, alignment=TA_RIGHT)

    # Header
    story.append(Paragraph("📚 ORDER MANAGEMENT SYSTEM", title_style))
    story.append(Paragraph("Book Distributor & Publisher", subtitle_style))
    story.append(Spacer(1, 3*mm))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1a237e')))
    story.append(Spacer(1, 3*mm))

    inv_num = order['invoice_number'] or f"INV-{order_id}"
    inv_date = order['invoice_date'] or order['order_date']

    # Invoice title
    story.append(Paragraph("TAX INVOICE", ParagraphStyle('INV', parent=styles['Normal'],
                            fontSize=14, fontName='Helvetica-Bold', alignment=TA_CENTER,
                            textColor=colors.HexColor('#d32f2f'))))
    story.append(Spacer(1, 3*mm))

    # Billing info table
    bill_data = [
        [Paragraph('<b>Invoice No:</b>', normal_small),
         Paragraph(inv_num, normal_small),
         Paragraph('<b>Bill To:</b>', normal_small),
         Paragraph(f'<b>{order["customer_name"]}</b>', normal_small)],
        [Paragraph('<b>Invoice Date:</b>', normal_small),
         Paragraph(str(inv_date), normal_small),
         Paragraph('', normal_small),
         Paragraph(order["address"] or '', normal_small)],
        [Paragraph('<b>Order No:</b>', normal_small),
         Paragraph(order['order_number'], normal_small),
         Paragraph('', normal_small),
         Paragraph(f'{order["city"] or ""}, {order["state"] or ""} - {order["pincode"] or ""}', normal_small)],
        [Paragraph('<b>Order Date:</b>', normal_small),
         Paragraph(str(order['order_date']), normal_small),
         Paragraph('<b>Phone:</b>', normal_small),
         Paragraph(order["phone"] or '', normal_small)],
        [Paragraph('<b>Status:</b>', normal_small),
         Paragraph(order['status'], normal_small),
         Paragraph('<b>GST No:</b>', normal_small),
         Paragraph(order["gst_number"] or 'N/A', normal_small)],
    ]

    bill_table = Table(bill_data, colWidths=[35*mm, 45*mm, 30*mm, 65*mm])
    bill_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, -1), colors.HexColor('#e8eaf6')),
        ('BACKGROUND', (2, 0), (3, -1), colors.HexColor('#fafafa')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.grey),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(bill_table)
    story.append(Spacer(1, 5*mm))

    # Items table
    headers = ['#', 'Product Name', 'Code', 'Qty', 'Unit Price', 'Disc%', 'Total']
    table_data = [headers]

    for i, item in enumerate(items, 1):
        table_data.append([
            str(i),
            item['product_name'],
            item['code'],
            str(item['quantity']),
            f"₹{item['unit_price']:.2f}",
            f"{item['discount_pct']:.1f}%",
            f"₹{item['total']:.2f}"
        ])

    items_table = Table(table_data, colWidths=[8*mm, 60*mm, 22*mm, 14*mm, 24*mm, 14*mm, 28*mm])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (1, 1), (1, -1), 'LEFT'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.grey),
        ('INNERGRID', (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 4*mm))

    # Summary
    summary_data = [
        ['', '', '', '', '', 'Subtotal:', f"₹{order['total_amount']:.2f}"],
        ['', '', '', '', '', 'Discount:', f"₹{order['discount']:.2f}"],
        ['', '', '', '', '', 'Tax/GST:', f"₹{order['tax']:.2f}"],
        ['', '', '', '', '', 'TOTAL:', f"₹{order['final_amount']:.2f}"],
    ]
    summary_table = Table(summary_data, colWidths=[8*mm, 60*mm, 22*mm, 14*mm, 24*mm, 24*mm, 28*mm])
    summary_table.setStyle(TableStyle([
        ('ALIGN', (5, 0), (6, -1), 'RIGHT'),
        ('FONTNAME', (5, -1), (6, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (5, -1), (6, -1), colors.HexColor('#1a237e')),
        ('TEXTCOLOR', (5, -1), (6, -1), colors.white),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LINEABOVE', (5, -1), (6, -1), 1, colors.HexColor('#1a237e')),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 8*mm))

    # Payment status
    pay_color = colors.HexColor('#2e7d32') if order['payment_status'] == 'Paid' else colors.HexColor('#c62828')
    story.append(Paragraph(f"Payment Status: <font color='{'#2e7d32' if order['payment_status']=='Paid' else '#c62828'}'><b>{order['payment_status']}</b></font>  |  Mode: {order['payment_mode'] or 'N/A'}", normal_small))
    story.append(Spacer(1, 5*mm))

    # Notes
    if order['notes']:
        story.append(Paragraph(f"<b>Notes:</b> {order['notes']}", normal_small))
        story.append(Spacer(1, 3*mm))

    # Footer
    story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph("Thank you for your business! | This is a computer generated invoice.",
                            ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8,
                                           textColor=colors.grey, alignment=TA_CENTER)))

    doc.build(story)
    buffer.seek(0)
    return buffer
