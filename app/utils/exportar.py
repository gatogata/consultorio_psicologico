import io
from datetime import datetime
from flask import make_response

# ── Excel ──────────────────────────────────────────────────────────────────
def exportar_excel(nombre_archivo, hojas):
    """
    hojas: lista de dicts con:
      - titulo: nombre de la hoja
      - encabezados: lista de strings
      - filas: lista de listas con los datos
      - totales (opcional): lista con fila de totales
    """
    from openpyxl import Workbook
    from openpyxl.styles import (Font, PatternFill, Alignment,
                                  Border, Side, numbers)
    from openpyxl.utils import get_column_letter

    wb  = Workbook()
    wb.remove(wb.active)  # quitar hoja vacía por defecto

    COLOR_HEADER  = '1A56DB'   # azul primario
    COLOR_SUBTOT  = 'E8F0FE'   # azul claro para totales
    COLOR_ALTROW  = 'F8F9FA'   # gris muy claro filas alternas
    BORDE = Border(
        left=Side(style='thin', color='DEE2E6'),
        right=Side(style='thin', color='DEE2E6'),
        top=Side(style='thin', color='DEE2E6'),
        bottom=Side(style='thin', color='DEE2E6')
    )

    for hoja_data in hojas:
        ws     = wb.create_sheet(title=hoja_data['titulo'][:31])
        enc    = hoja_data['encabezados']
        filas  = hoja_data['filas']
        totales = hoja_data.get('totales')

        # ── Título de la hoja ──────────────────────────────────────────
        ws.merge_cells(start_row=1, start_column=1,
                       end_row=1,   end_column=len(enc))
        celda_titulo = ws.cell(row=1, column=1,
                               value=hoja_data.get('titulo_largo',
                                                    hoja_data['titulo']))
        celda_titulo.font      = Font(bold=True, size=13, color='FFFFFF')
        celda_titulo.fill      = PatternFill('solid', fgColor=COLOR_HEADER)
        celda_titulo.alignment = Alignment(horizontal='center',
                                           vertical='center')
        ws.row_dimensions[1].height = 28

        # Fecha de generación
        ws.merge_cells(start_row=2, start_column=1,
                       end_row=2,   end_column=len(enc))
        celda_fecha = ws.cell(
            row=2, column=1,
            value=f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        celda_fecha.font      = Font(italic=True, size=9, color='6C757D')
        celda_fecha.alignment = Alignment(horizontal='right')
        ws.row_dimensions[2].height = 16

        # ── Encabezados ────────────────────────────────────────────────
        for col, texto in enumerate(enc, start=1):
            c = ws.cell(row=3, column=col, value=texto)
            c.font      = Font(bold=True, color='FFFFFF', size=10)
            c.fill      = PatternFill('solid', fgColor=COLOR_HEADER)
            c.alignment = Alignment(horizontal='center', vertical='center',
                                    wrap_text=True)
            c.border    = BORDE
        ws.row_dimensions[3].height = 22

        # ── Filas de datos ─────────────────────────────────────────────
        for fila_idx, fila in enumerate(filas, start=4):
            es_par = (fila_idx % 2 == 0)
            for col, valor in enumerate(fila, start=1):
                c = ws.cell(row=fila_idx, column=col, value=valor)
                c.border    = BORDE
                c.alignment = Alignment(vertical='center', wrap_text=False)
                if es_par:
                    c.fill = PatternFill('solid', fgColor=COLOR_ALTROW)
                # Formato moneda si el encabezado contiene 'Bs.' o 'Monto'
                enc_lower = enc[col - 1].lower()
                if any(k in enc_lower for k in ['bs.', 'monto', 'ingreso',
                                                  'pagado', 'total bs']):
                    c.number_format = '#,##0.00'

        # ── Fila de totales ────────────────────────────────────────────
        if totales:
            fila_tot = len(filas) + 4
            for col, valor in enumerate(totales, start=1):
                c = ws.cell(row=fila_tot, column=col, value=valor)
                c.font      = Font(bold=True, size=10)
                c.fill      = PatternFill('solid', fgColor=COLOR_SUBTOT)
                c.border    = BORDE
                c.alignment = Alignment(horizontal='center')
                enc_lower = enc[col - 1].lower()
                if any(k in enc_lower for k in ['bs.', 'monto', 'ingreso',
                                                  'pagado', 'total bs']):
                    c.number_format = '#,##0.00'

        # ── Ancho de columnas automático ───────────────────────────────
        for col in range(1, len(enc) + 1):
            max_len = len(str(enc[col - 1]))
            for fila in filas:
                val = fila[col - 1] if col - 1 < len(fila) else ''
                max_len = max(max_len, len(str(val)) if val is not None else 0)
            ws.column_dimensions[get_column_letter(col)].width = \
                min(max_len + 4, 40)

        # Fijar encabezados al hacer scroll
        ws.freeze_panes = 'A4'

    # ── Respuesta HTTP ─────────────────────────────────────────────────
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = \
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = \
        f'attachment; filename="{nombre_archivo}.xlsx"'
    return response


# ── PDF ────────────────────────────────────────────────────────────────────
def exportar_pdf(nombre_archivo, titulo, subtitulo, encabezados,
                 filas, totales=None, orientacion='portrait'):
    """
    Genera un PDF con tabla de datos usando ReportLab.
    orientacion: 'portrait' | 'landscape'
    """
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                     Paragraph, Spacer, HRFlowable)
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

    buffer   = io.BytesIO()
    pagesize = landscape(A4) if orientacion == 'landscape' else A4

    doc = SimpleDocTemplate(
        buffer,
        pagesize=pagesize,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    # Estilos
    styles   = getSampleStyleSheet()
    COLOR_PRIMARY  = colors.HexColor('#1A56DB')
    COLOR_HEADER   = colors.HexColor('#1A56DB')
    COLOR_ALT      = colors.HexColor('#F8F9FA')
    COLOR_TOTAL    = colors.HexColor('#E8F0FE')
    COLOR_TEXT     = colors.HexColor('#212529')
    COLOR_MUTED    = colors.HexColor('#6C757D')

    estilo_titulo = ParagraphStyle(
        'Titulo', parent=styles['Title'],
        fontSize=16, textColor=COLOR_PRIMARY,
        spaceAfter=4, alignment=TA_LEFT, fontName='Helvetica-Bold')
    estilo_sub = ParagraphStyle(
        'Sub', parent=styles['Normal'],
        fontSize=9, textColor=COLOR_MUTED,
        spaceAfter=2, alignment=TA_LEFT)
    estilo_fecha = ParagraphStyle(
        'Fecha', parent=styles['Normal'],
        fontSize=8, textColor=COLOR_MUTED,
        spaceAfter=0, alignment=TA_RIGHT)

    elementos = []

    # Encabezado del documento
    elementos.append(Paragraph(titulo, estilo_titulo))
    if subtitulo:
        elementos.append(Paragraph(subtitulo, estilo_sub))
    elementos.append(
        Paragraph(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                  estilo_fecha))
    elementos.append(Spacer(1, 0.3 * cm))
    elementos.append(HRFlowable(width='100%', thickness=2,
                                 color=COLOR_PRIMARY, spaceAfter=8))
    elementos.append(Spacer(1, 0.3 * cm))

    # Construir datos de tabla
    datos_tabla = [encabezados] + filas
    if totales:
        datos_tabla.append(totales)

    # Calcular anchos de columna proporcionales
    page_w   = pagesize[0] - 3 * cm
    n_cols   = len(encabezados)
    col_w    = page_w / n_cols

    # Estilo de la tabla
    estilo_tabla = TableStyle([
        # Encabezado
        ('BACKGROUND',    (0, 0), (-1, 0), COLOR_HEADER),
        ('TEXTCOLOR',     (0, 0), (-1, 0), colors.white),
        ('FONTNAME',      (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',      (0, 0), (-1, 0), 8),
        ('ALIGN',         (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN',        (0, 0), (-1, 0), 'MIDDLE'),
        ('ROWBACKGROUND', (0, 0), (-1, 0), COLOR_HEADER),
        ('TOPPADDING',    (0, 0), (-1, 0), 7),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 7),
        # Filas de datos
        ('FONTNAME',      (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE',      (0, 1), (-1, -1), 8),
        ('TEXTCOLOR',     (0, 1), (-1, -1), COLOR_TEXT),
        ('ALIGN',         (0, 1), (-1, -1), 'CENTER'),
        ('VALIGN',        (0, 1), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',    (0, 1), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
        # Bordes
        ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#DEE2E6')),
        ('BOX',           (0, 0), (-1, -1), 1,   COLOR_PRIMARY),
        # Filas alternas
        *[('BACKGROUND', (0, i), (-1, i), COLOR_ALT)
          for i in range(2, len(datos_tabla), 2)
          if not (totales and i == len(datos_tabla) - 1)],
    ])

    # Fila de totales
    if totales:
        idx = len(datos_tabla) - 1
        estilo_tabla.add('BACKGROUND', (0, idx), (-1, idx), COLOR_TOTAL)
        estilo_tabla.add('FONTNAME',   (0, idx), (-1, idx), 'Helvetica-Bold')
        estilo_tabla.add('FONTSIZE',   (0, idx), (-1, idx), 8)
        estilo_tabla.add('TEXTCOLOR',  (0, idx), (-1, idx), COLOR_PRIMARY)

    tabla = Table(datos_tabla, colWidths=[col_w] * n_cols,
                  repeatRows=1, hAlign='LEFT')
    tabla.setStyle(estilo_tabla)
    elementos.append(tabla)

    # Pie de página con número de registros
    elementos.append(Spacer(1, 0.4 * cm))
    n_filas = len(filas)
    elementos.append(Paragraph(
        f"Total de registros: {n_filas}",
        ParagraphStyle('pie', parent=styles['Normal'],
                       fontSize=8, textColor=COLOR_MUTED,
                       alignment=TA_RIGHT)))

    # Función para pie de página con numeración
    def pie_pagina(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 7)
        canvas.setFillColor(COLOR_MUTED)
        canvas.drawString(1.5 * cm, 0.8 * cm,
                          f"Consultorio Psicológico — {titulo}")
        canvas.drawRightString(
            pagesize[0] - 1.5 * cm, 0.8 * cm,
            f"Página {doc.page}")
        canvas.restoreState()

    doc.build(elementos, onFirstPage=pie_pagina, onLaterPages=pie_pagina)
    buffer.seek(0)

    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = \
        f'attachment; filename="{nombre_archivo}.pdf"'
    return response