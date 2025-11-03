"""PDF Generation Service for Ventas and Cajas"""

import io
import httpx
from datetime import datetime
from typing import List, Optional, Dict, Any
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

from app.schemas.venta import (
    VentaResponse,
    DetalleVentaResponse,
    ReporteVentasResponse,
    ReporteVentasGrupo,
    VentaReporteItem
)
from app.schemas.configuracion import ConfiguracionOut
from app.schemas.caja import CajaResponse, ReporteCajasFiltros
from app.schemas.cliente import (
    ReporteClientesResponse,
    ReporteClientesGrupo,
    ClienteReporteItem
)
from app.domain.entities.pedido import Pedido, PedidoItem


class PDFService:
    """Service for generating PDF documents for ventas"""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom styles for the PDF"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#2563eb'),
            alignment=TA_CENTER,
            spaceAfter=30
        ))

        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#475569'),
            alignment=TA_CENTER,
            spaceAfter=20
        ))

        # Header info style
        self.styles.add(ParagraphStyle(
            name='HeaderInfo',
            parent=self.styles['Normal'],
            fontSize=10,
            textColor=colors.HexColor('#64748b'),
            alignment=TA_RIGHT
        ))

        # Status badge style
        self.styles.add(ParagraphStyle(
            name='StatusBadge',
            parent=self.styles['Normal'],
            fontSize=12,
            textColor=colors.white,
            alignment=TA_CENTER,
            backColor=colors.HexColor('#10b981')
        ))

    async def generate_venta_pdf(
        self,
        venta: VentaResponse,
        detalles: List[DetalleVentaResponse],
        cliente_nombre: Optional[str] = None,
        vendedor_nombre: Optional[str] = None,
        sucursal_nombre: Optional[str] = None,
        caja_nombre: Optional[str] = None,
        config: Optional[ConfiguracionOut] = None
    ) -> bytes:
        """Generate PDF for a venta with details"""

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )

        # Build PDF content
        story = []

        # Header with logo
        story.extend(await self._build_header(venta, config))

        # Company info from configuration
        story.extend(self._build_company_info(config))

        # Venta information
        story.extend(self._build_venta_info(
            venta, cliente_nombre, vendedor_nombre, sucursal_nombre, caja_nombre
        ))

        # Products table
        story.extend(self._build_products_table(detalles))

        # Totals section
        story.extend(self._build_totals_section(venta))

        # Footer
        story.extend(self._build_footer())

        # Build PDF
        doc.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    async def _build_header(self, venta: VentaResponse, config: Optional[ConfiguracionOut] = None) -> List:
        """Build PDF header with logo from MinIO"""
        elements = []

        # Logo from MinIO if available
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url, timeout=5.0)
                    if response.status_code == 200:
                        logo_buffer = io.BytesIO(response.content)
                        logo = Image(logo_buffer, width=2*inch, height=1*inch)
                        logo.hAlign = 'CENTER'
                        elements.append(logo)
                        elements.append(Spacer(1, 10))
            except Exception as e:
                # Si falla la carga del logo, continuar sin él
                print(f"Error al cargar logo desde MinIO: {e}")

        # Title
        title = Paragraph("COMPROBANTE DE VENTA", self.styles['CustomTitle'])
        elements.append(title)

        # Venta number
        venta_number = f"Venta #{venta.numero_venta or venta.id}"
        subtitle = Paragraph(venta_number, self.styles['CustomSubtitle'])
        elements.append(subtitle)

        # Date info
        date_info = f"Fecha: {venta.created_at.strftime('%d/%m/%Y %H:%M') if venta.created_at else 'N/A'}"
        date_para = Paragraph(date_info, self.styles['HeaderInfo'])
        elements.append(date_para)

        elements.append(Spacer(1, 20))

        return elements

    def _build_company_info(self, config: Optional[ConfiguracionOut] = None) -> List:
        """Build company information section from configuration"""
        elements = []

        # Company info from config or defaults
        company_name = config.nombre_empresa if config else 'CompraFácil E-commerce'
        direccion = config.direccion if config else 'Guatemala, Guatemala'
        telefono = config.telefono if config else 'Tel: +502 1234-5678'
        email = config.correo if config else 'info@comprafacil.com'

        # Company info table
        company_data = [
            [company_name],
            [direccion],
            [telefono],
            [email]
        ]

        company_table = Table(company_data, colWidths=[4*inch])
        company_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#475569')),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))

        elements.append(company_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_venta_info(
        self,
        venta: VentaResponse,
        cliente_nombre: Optional[str],
        vendedor_nombre: Optional[str],
        sucursal_nombre: Optional[str],
        caja_nombre: Optional[str]
    ) -> List:
        """Build venta information section"""
        elements = []

        # Status badge
        estado_map = {
            'creado': ('CREADO', colors.HexColor('#eab308')),
            'validado': ('VALIDADO', colors.HexColor('#3b82f6')),
            'autorizado': ('AUTORIZADO', colors.HexColor('#10b981')),
            'en_camino': ('EN CAMINO', colors.HexColor('#f97316')),
            'entregado': ('ENTREGADO', colors.HexColor('#8b5cf6')),
            'cerrado': ('CERRADO', colors.HexColor('#6b7280')),
            'anulado': ('ANULADO', colors.HexColor('#ef4444'))
        }

        # Handle both lowercase and uppercase estado values
        estado_key = str(venta.estado).lower()
        estado_display, estado_color = estado_map.get(estado_key, (str(venta.estado).upper(), colors.gray))

        # Information table
        info_data = [
            ['Estado:', estado_display],
            ['Tipo de Venta:', str(venta.tipo_venta).upper()],
            ['Cliente:', cliente_nombre or f'Cliente #{venta.cliente_id}'],
            ['Vendedor:', vendedor_nombre or f'Vendedor #{venta.vendedor_id}'],
            ['Sucursal:', sucursal_nombre or f'Sucursal #{venta.sucursal_id}'],
            ['Caja:', caja_nombre or f'Caja #{venta.caja_id or "N/A"}'],
        ]

        if venta.observaciones:
            info_data.append(['Observaciones:', venta.observaciones])

        info_table = Table(info_data, colWidths=[1.5*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))

        elements.append(info_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_products_table(self, detalles: List[DetalleVentaResponse]) -> List:
        """Build products table"""
        elements = []

        # Section title
        title = Paragraph("PRODUCTOS", self.styles['Heading3'])
        elements.append(title)
        elements.append(Spacer(1, 10))

        # Table headers
        headers = ['Descripción', 'Cant.', 'Precio Unit.', 'Desc.', 'Subtotal']

        # Table data
        table_data = [headers]

        for detalle in detalles:
            precio_formatted = f"Q {detalle.precio_unitario:,.2f}"
            descuento_formatted = f"{detalle.porcentaje_descuento}%"
            subtotal_formatted = f"Q {detalle.subtotal_item:,.2f}"

            row = [
                f"{detalle.descripcion_producto}\nID: {detalle.producto_id}",
                str(detalle.cantidad),
                precio_formatted,
                descuento_formatted,
                subtotal_formatted
            ]
            table_data.append(row)

        # Create table
        products_table = Table(table_data, colWidths=[2.5*inch, 0.6*inch, 1*inch, 0.7*inch, 1*inch])
        products_table.setStyle(TableStyle([
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            # Data styling
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),

            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),

            # Padding
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),

            # Alternating row colors
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))

        elements.append(products_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_totals_section(self, venta: VentaResponse) -> List:
        """Build totals summary section"""
        elements = []

        # Totals data
        totals_data = []

        if venta.subtotal:
            totals_data.append(['Subtotal:', f"Q {venta.subtotal:,.2f}"])

        if venta.total_descuento and venta.total_descuento > 0:
            totals_data.append(['Descuentos:', f"-Q {venta.total_descuento:,.2f}"])

        if venta.total_impuesto:
            impuesto_pct = venta.porcentaje_impuesto or 0
            totals_data.append([f'Impuestos ({impuesto_pct}%):', f"Q {venta.total_impuesto:,.2f}"])

        totals_data.append(['TOTAL:', f"Q {venta.total:,.2f}"])

        # Create totals table
        totals_table = Table(totals_data, colWidths=[1.5*inch, 1.5*inch], hAlign='RIGHT')
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -2), 'Helvetica'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -2), 10),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1f2937')),
            ('LINEBELOW', (0, -1), (-1, -1), 2, colors.HexColor('#374151')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))

        elements.append(totals_table)
        elements.append(Spacer(1, 40))

        return elements

    def _build_footer(self) -> List:
        """Build PDF footer"""
        elements = []

        # Footer text
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        elements.append(footer_para)

        elements.append(Spacer(1, 10))

        # Thank you message
        thank_you = Paragraph("¡Gracias por su compra!", self.styles['CustomSubtitle'])
        elements.append(thank_you)

        return elements

    async def generate_cierre_caja_pdf(
        self,
        caja: CajaResponse,
        monto_declarado: Decimal,
        monto_teorico: Decimal,
        diferencia: Decimal,
        caja_destino: Optional[CajaResponse] = None,
        detalle_denom: Optional[Dict[str, int]] = None,
        observaciones: Optional[str] = None,
        usuario_cierre: Optional[str] = None,
        config: Optional[ConfiguracionOut] = None
    ) -> bytes:
        """Generate PDF for caja closure"""

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )

        # Build PDF content
        story = []

        # Header with logo
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url, timeout=5.0)
                    if response.status_code == 200:
                        logo_buffer = io.BytesIO(response.content)
                        logo = Image(logo_buffer, width=2*inch, height=1*inch)
                        logo.hAlign = 'CENTER'
                        story.append(logo)
                        story.append(Spacer(1, 10))
            except Exception as e:
                print(f"Error al cargar logo desde MinIO: {e}")

        # Title
        title = Paragraph("COMPROBANTE DE CIERRE DE CAJA", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 20))

        # Fecha y hora
        fecha_cierre = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        fecha_para = Paragraph(f"<b>Fecha de Cierre:</b> {fecha_cierre}", self.styles['HeaderInfo'])
        story.append(fecha_para)
        story.append(Spacer(1, 20))

        # Información de la caja
        caja_info = [
            ['Código de Caja:', caja.codigo],
            ['Nombre:', caja.nombre],
            ['Moneda:', caja.moneda],
            ['Tipo:', 'Operativa' if caja.tipo_caja == 'operativa' else 'Cuenta Receptora'],
        ]
        if usuario_cierre:
            caja_info.append(['Usuario que cierra:', usuario_cierre])

        caja_table = Table(caja_info, colWidths=[2*inch, 3.5*inch])
        caja_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(caja_table)
        story.append(Spacer(1, 20))

        # Resumen de montos
        diferencia_color = colors.HexColor('#10b981') if diferencia == 0 else (
            colors.HexColor('#3b82f6') if diferencia > 0 else colors.HexColor('#ef4444')
        )

        montos_data = [
            ['CONCEPTO', 'MONTO'],
            ['Monto Teórico (Sistema)', f'Q {monto_teorico:,.2f}'],
            ['Monto Declarado (Conteo)', f'Q {monto_declarado:,.2f}'],
            ['Diferencia', f'Q {diferencia:,.2f}'],
        ]

        montos_table = Table(montos_data, colWidths=[3*inch, 2.5*inch])
        montos_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -2), 10),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, -1), (-1, -1), diferencia_color),
        ]))
        story.append(montos_table)
        story.append(Spacer(1, 20))

        # Detalle de denominaciones si existe
        if detalle_denom:
            denom_title = Paragraph("<b>Detalle de Denominaciones</b>", self.styles['Heading3'])
            story.append(denom_title)
            story.append(Spacer(1, 10))

            denom_data = [['Denominación', 'Cantidad', 'Subtotal']]
            for denom, cantidad in sorted(detalle_denom.items(), key=lambda x: float(x[0]), reverse=True):
                if cantidad > 0:
                    denom_float = float(denom)
                    subtotal = denom_float * cantidad
                    denom_data.append([
                        f'Q {denom_float:,.2f}',
                        str(cantidad),
                        f'Q {subtotal:,.2f}'
                    ])

            denom_table = Table(denom_data, colWidths=[2*inch, 1.5*inch, 2*inch])
            denom_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'CENTER'),
                ('ALIGN', (2, 1), (2, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(denom_table)
            story.append(Spacer(1, 20))

        # Cuenta destino
        if caja_destino:
            destino_title = Paragraph("<b>Transferencia a Cuenta Receptora</b>", self.styles['Heading3'])
            story.append(destino_title)
            story.append(Spacer(1, 10))

            destino_data = [
                ['Cuenta Destino:', caja_destino.codigo],
                ['Nombre:', caja_destino.nombre],
                ['Monto Transferido:', f'Q {monto_declarado:,.2f}'],
            ]

            destino_table = Table(destino_data, colWidths=[2*inch, 3.5*inch])
            destino_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fef3c7')),
            ]))
            story.append(destino_table)
            story.append(Spacer(1, 20))

        # Observaciones
        if observaciones:
            obs_title = Paragraph("<b>Observaciones</b>", self.styles['Heading3'])
            story.append(obs_title)
            story.append(Spacer(1, 10))

            obs_para = Paragraph(observaciones, self.styles['Normal'])
            story.append(obs_para)
            story.append(Spacer(1, 20))

        # Firmas
        story.append(Spacer(1, 40))

        firmas_data = [
            ['_____________________________', '_____________________________'],
            ['Firma del Cajero', 'Firma del Supervisor']
        ]

        firmas_table = Table(firmas_data, colWidths=[2.5*inch, 2.5*inch])
        firmas_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, 1), 9),
            ('TOPPADDING', (0, 1), (-1, 1), 10),
        ]))
        story.append(firmas_table)

        # Footer
        story.append(Spacer(1, 30))
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        story.append(footer_para)

        # Build PDF
        doc.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    async def generate_reporte_clientes_pdf(
        self,
        reporte: ReporteClientesResponse,
        config: Optional[ConfiguracionOut] = None,
        usuario_generador: Optional[str] = None
    ) -> bytes:
        """Generate PDF for clientes report"""

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )

        # Build PDF content
        story = []

        # Header with logo
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url, timeout=5.0)
                    if response.status_code == 200:
                        logo_buffer = io.BytesIO(response.content)
                        logo = Image(logo_buffer, width=2*inch, height=1*inch)
                        logo.hAlign = 'CENTER'
                        story.append(logo)
                        story.append(Spacer(1, 10))
            except Exception as e:
                print(f"Error al cargar logo desde MinIO: {e}")

        # Title
        title = Paragraph("REPORTE DE CLIENTES", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 10))

        # Company info
        if config:
            company_name = config.nombre_empresa
            company_info = Paragraph(f"<b>{company_name}</b>", self.styles['CustomSubtitle'])
            story.append(company_info)
            story.append(Spacer(1, 5))

        # Fecha de generación y usuario
        fecha_generacion = reporte.estadisticas.fecha_generacion.strftime('%d/%m/%Y %H:%M')
        info_text = f"<b>Fecha de Generación:</b> {fecha_generacion}"
        if usuario_generador:
            info_text += f"<br/><b>Generado por:</b> {usuario_generador}"
        info_para = Paragraph(info_text, self.styles['Normal'])
        story.append(info_para)
        story.append(Spacer(1, 20))

        # Filtros aplicados
        story.append(Paragraph("<b>Filtros Aplicados</b>", self.styles['Heading3']))
        story.append(Spacer(1, 5))

        filtros_data = []
        if reporte.filtros_aplicados.fecha_desde:
            filtros_data.append([
                'Fecha Desde:',
                reporte.filtros_aplicados.fecha_desde.strftime('%d/%m/%Y')
            ])
        if reporte.filtros_aplicados.fecha_hasta:
            filtros_data.append([
                'Fecha Hasta:',
                reporte.filtros_aplicados.fecha_hasta.strftime('%d/%m/%Y')
            ])
        if reporte.filtros_aplicados.estado is not None:
            estado_text = "Activos" if reporte.filtros_aplicados.estado else "Inactivos"
            filtros_data.append(['Estado:', estado_text])
        if reporte.filtros_aplicados.busqueda:
            filtros_data.append(['Búsqueda:', reporte.filtros_aplicados.busqueda])
        if reporte.filtros_aplicados.agrupar_por:
            filtros_data.append(['Agrupado por:', reporte.filtros_aplicados.agrupar_por])

        if filtros_data:
            filtros_table = Table(filtros_data, colWidths=[1.5*inch, 4*inch])
            filtros_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            story.append(filtros_table)
        else:
            story.append(Paragraph("Sin filtros aplicados", self.styles['Normal']))

        story.append(Spacer(1, 20))

        # Estadísticas
        story.append(Paragraph("<b>Resumen Estadístico</b>", self.styles['Heading3']))
        story.append(Spacer(1, 5))

        stats_data = [
            ['ESTADÍSTICA', 'VALOR'],
            ['Total de Clientes', str(reporte.estadisticas.total_clientes)],
            ['Clientes Activos', str(reporte.estadisticas.clientes_activos)],
            ['Clientes Inactivos', str(reporte.estadisticas.clientes_inactivos)],
            ['Clientes con Email', str(reporte.estadisticas.clientes_con_email)],
        ]

        stats_table = Table(stats_data, colWidths=[3*inch, 2.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 30))

        # Clientes por grupo
        for grupo in reporte.grupos:
            story.append(Paragraph(
                f"<b>{grupo.nombre_grupo}</b> ({grupo.total_clientes} clientes)",
                self.styles['Heading3']
            ))
            story.append(Spacer(1, 10))

            # Table headers
            headers = ['Código', 'Nombre', 'Email', 'Teléfono', 'Estado', 'Sucursal']

            # Table data
            table_data = [headers]

            for cliente in grupo.clientes:
                row = [
                    cliente.codigo,
                    cliente.nombre_completo,
                    cliente.email or 'N/A',
                    cliente.telefono,
                    cliente.estado,
                    cliente.sucursal or 'N/A'
                ]
                table_data.append(row)

            # Create table
            clientes_table = Table(
                table_data,
                colWidths=[0.9*inch, 1.5*inch, 1.3*inch, 1.0*inch, 0.7*inch, 1.0*inch]
            )
            clientes_table.setStyle(TableStyle([
                # Header styling
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

                # Data styling
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'LEFT'),
                ('ALIGN', (2, 1), (2, -1), 'LEFT'),
                ('ALIGN', (3, 1), (3, -1), 'CENTER'),
                ('ALIGN', (4, 1), (4, -1), 'CENTER'),
                ('ALIGN', (5, 1), (5, -1), 'LEFT'),

                # Grid
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),

                # Padding
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),

                # Alternating row colors
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
            ]))

            story.append(clientes_table)
            story.append(Spacer(1, 20))

        # Footer
        story.append(Spacer(1, 20))
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        story.append(footer_para)

        # Build PDF
        doc.build(story)

        pdf_bytes_final = buffer.getvalue()
        buffer.close()

        return pdf_bytes_final

    async def generate_reporte_ventas_pdf(
        self,
        reporte: ReporteVentasResponse,
        config: ConfiguracionOut,
        usuario_generador: Optional[str] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de ventas.

        Args:
            reporte: Datos del reporte de ventas
            config: Configuración de la empresa
            usuario_generador: Nombre del usuario que generó el reporte

        Returns:
            Bytes del PDF generado
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=60,
            bottomMargin=40
        )

        story = []

        # Logo (si existe)
        logo_url = None
        if config.logo_url:
            try:
                # Intentar obtener la imagen del logo desde MinIO
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url)
                    if response.status_code == 200:
                        logo_bytes = io.BytesIO(response.content)
                        logo_img = Image(logo_bytes, width=2*inch, height=1*inch, kind='proportional')
                        story.append(logo_img)
                        story.append(Spacer(1, 12))
            except Exception as e:
                # Si falla, continuar sin logo
                print(f"Error al obtener logo: {e}")

        # Título del reporte
        titulo = Paragraph("REPORTE DE VENTAS", self.styles['CustomTitle'])
        story.append(titulo)

        # Información de empresa
        if config.nombre_empresa:
            empresa_para = Paragraph(
                f"<b>{config.nombre_empresa}</b>",
                ParagraphStyle(
                    name='EmpresaStyle',
                    parent=self.styles['Normal'],
                    fontSize=14,
                    alignment=TA_CENTER,
                    textColor=colors.HexColor('#1e40af')
                )
            )
            story.append(empresa_para)
            story.append(Spacer(1, 20))

        # Información de generación
        fecha_gen = reporte.estadisticas.fecha_generacion.strftime("%d/%m/%Y %H:%M")
        info_text = f"Generado: {fecha_gen}"
        if usuario_generador:
            info_text += f" | Por: {usuario_generador}"
        info_para = Paragraph(info_text, self.styles['HeaderInfo'])
        story.append(info_para)
        story.append(Spacer(1, 20))

        # Filtros aplicados
        filtros_title = Paragraph("<b>Filtros Aplicados</b>", self.styles['Heading2'])
        story.append(filtros_title)
        story.append(Spacer(1, 10))

        filtros_data = []
        filtros_data.append([
            Paragraph("<b>Fecha Desde:</b>", self.styles['Normal']),
            Paragraph(reporte.filtros_aplicados.fecha_desde.strftime("%d/%m/%Y"), self.styles['Normal'])
        ])
        filtros_data.append([
            Paragraph("<b>Fecha Hasta:</b>", self.styles['Normal']),
            Paragraph(reporte.filtros_aplicados.fecha_hasta.strftime("%d/%m/%Y"), self.styles['Normal'])
        ])

        if reporte.filtros_aplicados.estado:
            filtros_data.append([
                Paragraph("<b>Estado:</b>", self.styles['Normal']),
                Paragraph(reporte.filtros_aplicados.estado.value, self.styles['Normal'])
            ])

        if reporte.filtros_aplicados.tipo_venta:
            filtros_data.append([
                Paragraph("<b>Tipo de Venta:</b>", self.styles['Normal']),
                Paragraph(reporte.filtros_aplicados.tipo_venta.value, self.styles['Normal'])
            ])

        if reporte.filtros_aplicados.sucursal_id:
            filtros_data.append([
                Paragraph("<b>Sucursal ID:</b>", self.styles['Normal']),
                Paragraph(str(reporte.filtros_aplicados.sucursal_id), self.styles['Normal'])
            ])

        if reporte.filtros_aplicados.vendedor_id:
            filtros_data.append([
                Paragraph("<b>Vendedor ID:</b>", self.styles['Normal']),
                Paragraph(str(reporte.filtros_aplicados.vendedor_id), self.styles['Normal'])
            ])

        filtros_data.append([
            Paragraph("<b>Agrupar Por:</b>", self.styles['Normal']),
            Paragraph(reporte.filtros_aplicados.agrupar_por, self.styles['Normal'])
        ])

        filtros_table = Table(filtros_data, colWidths=[2*inch, 4*inch])
        filtros_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#334155')),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1'))
        ]))
        story.append(filtros_table)
        story.append(Spacer(1, 20))

        # Estadísticas generales
        stats_title = Paragraph("<b>Estadísticas Generales</b>", self.styles['Heading2'])
        story.append(stats_title)
        story.append(Spacer(1, 10))

        stats_data = [
            [
                Paragraph("<b>Total Ventas:</b>", self.styles['Normal']),
                Paragraph(str(reporte.estadisticas.total_ventas), self.styles['Normal']),
                Paragraph("<b>Monto Total:</b>", self.styles['Normal']),
                Paragraph(f"Q{reporte.estadisticas.monto_total:,.2f}", self.styles['Normal'])
            ],
            [
                Paragraph("<b>Descuentos:</b>", self.styles['Normal']),
                Paragraph(f"Q{reporte.estadisticas.monto_descuentos:,.2f}", self.styles['Normal']),
                Paragraph("<b>Impuestos:</b>", self.styles['Normal']),
                Paragraph(f"Q{reporte.estadisticas.monto_impuestos:,.2f}", self.styles['Normal'])
            ],
            [
                Paragraph("<b>Promedio por Venta:</b>", self.styles['Normal']),
                Paragraph(f"Q{reporte.estadisticas.promedio_venta:,.2f}", self.styles['Normal']),
                Paragraph("", self.styles['Normal']),
                Paragraph("", self.styles['Normal'])
            ]
        ]

        stats_table = Table(stats_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#dbeafe')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e3a8a')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#93c5fd'))
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 20))

        # Ventas por estado
        if reporte.estadisticas.ventas_por_estado:
            estado_title = Paragraph("<b>Ventas por Estado</b>", self.styles['Heading3'])
            story.append(estado_title)
            story.append(Spacer(1, 8))

            estado_data = [["Estado", "Cantidad"]]
            for estado, cantidad in reporte.estadisticas.ventas_por_estado.items():
                estado_data.append([estado, str(cantidad)])

            estado_table = Table(estado_data, colWidths=[3*inch, 3*inch])
            estado_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))
            story.append(estado_table)
            story.append(Spacer(1, 15))

        # Ventas por tipo
        if reporte.estadisticas.ventas_por_tipo:
            tipo_title = Paragraph("<b>Ventas por Tipo</b>", self.styles['Heading3'])
            story.append(tipo_title)
            story.append(Spacer(1, 8))

            tipo_data = [["Tipo", "Cantidad"]]
            for tipo, cantidad in reporte.estadisticas.ventas_por_tipo.items():
                tipo_data.append([tipo, str(cantidad)])

            tipo_table = Table(tipo_data, colWidths=[3*inch, 3*inch])
            tipo_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))
            story.append(tipo_table)
            story.append(Spacer(1, 20))

        # Salto de página antes de grupos
        story.append(PageBreak())

        # Grupos de ventas
        for grupo in reporte.grupos:
            grupo_title = Paragraph(
                f"<b>{grupo.nombre_grupo}</b> - {grupo.total_ventas} ventas | Total: Q{grupo.monto_total:,.2f}",
                self.styles['Heading2']
            )
            story.append(grupo_title)
            story.append(Spacer(1, 10))

            # Tabla de ventas del grupo
            ventas_headers = ["Nº Venta", "Fecha", "Cliente", "Vendedor", "Tipo", "Estado", "Total"]
            ventas_data = [ventas_headers]

            for venta in grupo.ventas:
                ventas_data.append([
                    venta.numero_venta,
                    venta.fecha_venta.strftime("%d/%m/%Y"),
                    venta.cliente_nombre[:20] + "..." if len(venta.cliente_nombre) > 20 else venta.cliente_nombre,
                    venta.vendedor_nombre[:15] + "..." if len(venta.vendedor_nombre) > 15 else venta.vendedor_nombre,
                    venta.tipo_venta,
                    venta.estado,
                    f"Q{venta.total:,.2f}"
                ])

            ventas_table = Table(
                ventas_data,
                colWidths=[1*inch, 0.9*inch, 1.2*inch, 1*inch, 0.8*inch, 0.8*inch, 0.8*inch]
            )
            ventas_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))

            story.append(ventas_table)
            story.append(Spacer(1, 20))

        # Footer
        story.append(Spacer(1, 20))
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        story.append(footer_para)

        # Build PDF
        doc.build(story)

        pdf_bytes_final = buffer.getvalue()
        buffer.close()

        return pdf_bytes_final

    async def generar_reporte_cajas_pdf(
        self,
        reporte_data: Dict[str, Any],
        filtros: ReporteCajasFiltros,
        config: Optional[ConfiguracionOut] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de cajas.

        Args:
            reporte_data: Datos del reporte de cajas
            filtros: Filtros aplicados al reporte
            config: Configuración de la empresa

        Returns:
            Bytes del PDF generado
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=60,
            bottomMargin=40
        )

        story = []

        # Logo (si existe)
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url)
                    if response.status_code == 200:
                        logo_bytes = io.BytesIO(response.content)
                        logo_img = Image(logo_bytes, width=2*inch, height=1*inch, kind='proportional')
                        story.append(logo_img)
                        story.append(Spacer(1, 12))
            except Exception as e:
                print(f"Error al obtener logo: {e}")

        # Título del reporte
        titulo = Paragraph("REPORTE DE CAJAS", self.styles['CustomTitle'])
        story.append(titulo)

        # Información de empresa
        if config and config.nombre_empresa:
            empresa_para = Paragraph(
                f"<b>{config.nombre_empresa}</b>",
                ParagraphStyle(
                    name='EmpresaCajasStyle',
                    parent=self.styles['Normal'],
                    fontSize=14,
                    alignment=TA_CENTER,
                    textColor=colors.HexColor('#1e40af')
                )
            )
            story.append(empresa_para)
            story.append(Spacer(1, 20))

        # Información de la caja (si aplica)
        caja_info = reporte_data.get('caja_info')
        if caja_info:
            caja_title = Paragraph("<b>Información de Caja</b>", self.styles['Heading2'])
            story.append(caja_title)
            story.append(Spacer(1, 10))

            caja_data = [
                [
                    Paragraph("<b>Código:</b>", self.styles['Normal']),
                    Paragraph(str(caja_info.get('codigo', 'N/A')), self.styles['Normal']),
                    Paragraph("<b>Nombre:</b>", self.styles['Normal']),
                    Paragraph(str(caja_info.get('nombre', 'N/A')), self.styles['Normal'])
                ],
                [
                    Paragraph("<b>Sucursal:</b>", self.styles['Normal']),
                    Paragraph(str(caja_info.get('sucursal_nombre', 'N/A')), self.styles['Normal']),
                    Paragraph("<b>Estado:</b>", self.styles['Normal']),
                    Paragraph(str(caja_info.get('estado', 'N/A')), self.styles['Normal'])
                ]
            ]

            caja_table = Table(caja_data, colWidths=[1.2*inch, 1.8*inch, 1.2*inch, 1.8*inch])
            caja_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fef3c7')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#92400e')),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#fcd34d'))
            ]))
            story.append(caja_table)
            story.append(Spacer(1, 20))

        # Filtros aplicados
        filtros_title = Paragraph("<b>Filtros Aplicados</b>", self.styles['Heading2'])
        story.append(filtros_title)
        story.append(Spacer(1, 10))

        filtros_data = []

        # Convertir fecha_desde y fecha_hasta a datetime si son strings
        fecha_desde_str = filtros.fecha_desde
        fecha_hasta_str = filtros.fecha_hasta

        if isinstance(fecha_desde_str, str):
            filtros_data.append([
                Paragraph("<b>Fecha Desde:</b>", self.styles['Normal']),
                Paragraph(fecha_desde_str, self.styles['Normal'])
            ])
        elif fecha_desde_str:
            filtros_data.append([
                Paragraph("<b>Fecha Desde:</b>", self.styles['Normal']),
                Paragraph(fecha_desde_str.strftime("%d/%m/%Y"), self.styles['Normal'])
            ])

        if isinstance(fecha_hasta_str, str):
            filtros_data.append([
                Paragraph("<b>Fecha Hasta:</b>", self.styles['Normal']),
                Paragraph(fecha_hasta_str, self.styles['Normal'])
            ])
        elif fecha_hasta_str:
            filtros_data.append([
                Paragraph("<b>Fecha Hasta:</b>", self.styles['Normal']),
                Paragraph(fecha_hasta_str.strftime("%d/%m/%Y"), self.styles['Normal'])
            ])

        if filtros.tipo_movimiento:
            filtros_data.append([
                Paragraph("<b>Tipo de Movimiento:</b>", self.styles['Normal']),
                Paragraph(str(filtros.tipo_movimiento), self.styles['Normal'])
            ])

        if filtros.origen:
            filtros_data.append([
                Paragraph("<b>Origen:</b>", self.styles['Normal']),
                Paragraph(str(filtros.origen), self.styles['Normal'])
            ])

        if filtros_data:
            filtros_table = Table(filtros_data, colWidths=[2*inch, 4*inch])
            filtros_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#334155')),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1'))
            ]))
            story.append(filtros_table)
        story.append(Spacer(1, 20))

        # Estadísticas del período
        estadisticas = reporte_data.get('estadisticas', {})
        stats_title = Paragraph("<b>Estadísticas del Período</b>", self.styles['Heading2'])
        story.append(stats_title)
        story.append(Spacer(1, 10))

        total_ingresos = float(estadisticas.get('total_ingresos', 0))
        total_egresos = float(estadisticas.get('total_egresos', 0))
        saldo_inicial = float(estadisticas.get('saldo_inicial_periodo', 0))
        saldo_final = float(estadisticas.get('saldo_final_periodo', 0))
        diferencia = float(estadisticas.get('diferencia', 0))

        stats_data = [
            [
                Paragraph("<b>Total Ingresos:</b>", self.styles['Normal']),
                Paragraph(f"Q{total_ingresos:,.2f}",
                         ParagraphStyle(name='IngresoStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#059669'))),
                Paragraph("<b>Total Egresos:</b>", self.styles['Normal']),
                Paragraph(f"Q{total_egresos:,.2f}",
                         ParagraphStyle(name='EgresoStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#dc2626')))
            ],
            [
                Paragraph("<b>Saldo Inicial:</b>", self.styles['Normal']),
                Paragraph(f"Q{saldo_inicial:,.2f}", self.styles['Normal']),
                Paragraph("<b>Saldo Final:</b>", self.styles['Normal']),
                Paragraph(f"Q{saldo_final:,.2f}", self.styles['Normal'])
            ],
            [
                Paragraph("<b>Diferencia:</b>", self.styles['Normal']),
                Paragraph(f"Q{diferencia:,.2f}",
                         ParagraphStyle(name='DiferenciaStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#059669') if diferencia >= 0 else colors.HexColor('#dc2626'))),
                Paragraph("<b>Cantidad Ingresos:</b>", self.styles['Normal']),
                Paragraph(str(estadisticas.get('cantidad_ingresos', 0)), self.styles['Normal'])
            ],
            [
                Paragraph("<b>Cantidad Egresos:</b>", self.styles['Normal']),
                Paragraph(str(estadisticas.get('cantidad_egresos', 0)), self.styles['Normal']),
                Paragraph("", self.styles['Normal']),
                Paragraph("", self.styles['Normal'])
            ]
        ]

        stats_table = Table(stats_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#dbeafe')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e3a8a')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#93c5fd'))
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 20))

        # Resumen por origen
        resumen_origen = estadisticas.get('resumen_por_origen', [])
        if resumen_origen:
            origen_title = Paragraph("<b>Resumen por Origen</b>", self.styles['Heading3'])
            story.append(origen_title)
            story.append(Spacer(1, 8))

            origen_data = [["Origen", "Ingresos", "Egresos", "Cant. Mov."]]
            for item in resumen_origen:
                origen_data.append([
                    str(item.get('origen', 'N/A')),
                    f"Q{float(item.get('total_ingresos', 0)):,.2f}",
                    f"Q{float(item.get('total_egresos', 0)):,.2f}",
                    str(item.get('cantidad_movimientos', 0))
                ])

            origen_table = Table(origen_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
            origen_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))
            story.append(origen_table)
            story.append(Spacer(1, 20))

        # Movimientos detallados (limitar a 100 para evitar PDFs muy grandes)
        movimientos = reporte_data.get('movimientos', [])
        if movimientos:
            story.append(PageBreak())

            movs_title = Paragraph("<b>Movimientos Detallados</b>", self.styles['Heading2'])
            story.append(movs_title)
            story.append(Spacer(1, 10))

            # Limitar a 100 movimientos
            movimientos_limitados = movimientos[:100]

            if len(movimientos) > 100:
                nota = Paragraph(
                    f"<i>Nota: Se muestran los primeros 100 movimientos de un total de {len(movimientos)}.</i>",
                    self.styles['Normal']
                )
                story.append(nota)
                story.append(Spacer(1, 10))

            movs_data = [["Fecha/Hora", "Tipo", "Origen", "Concepto", "Monto"]]

            for mov in movimientos_limitados:
                # Convertir fecha_hora a string si es datetime
                fecha_hora = mov.get('fecha_hora')
                if isinstance(fecha_hora, str):
                    fecha_str = fecha_hora
                else:
                    fecha_str = fecha_hora.strftime("%d/%m/%Y %H:%M") if fecha_hora else 'N/A'

                tipo = str(mov.get('tipo', 'N/A'))
                monto = float(mov.get('monto', 0))
                monto_str = f"Q{monto:,.2f}"

                # Color según tipo
                tipo_color = colors.HexColor('#059669') if tipo == 'INGRESO' else colors.HexColor('#dc2626')

                concepto = str(mov.get('concepto', 'N/A'))
                # Truncar concepto si es muy largo
                if len(concepto) > 30:
                    concepto = concepto[:27] + "..."

                movs_data.append([
                    fecha_str,
                    tipo,
                    str(mov.get('origen', 'N/A')),
                    concepto,
                    monto_str
                ])

            movs_table = Table(movs_data, colWidths=[1.3*inch, 0.8*inch, 1*inch, 2*inch, 1*inch])
            movs_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('ALIGN', (0, 1), (0, -1), 'CENTER'),
                ('ALIGN', (1, 1), (1, -1), 'CENTER'),
                ('ALIGN', (2, 1), (2, -1), 'CENTER'),
                ('ALIGN', (3, 1), (3, -1), 'LEFT'),
                ('ALIGN', (4, 1), (4, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))
            story.append(movs_table)

        # Footer
        story.append(Spacer(1, 20))

        # Convertir fecha_generacion a datetime si es string
        fecha_gen = estadisticas.get('fecha_generacion')
        if isinstance(fecha_gen, str):
            fecha_gen_str = fecha_gen
        elif fecha_gen:
            fecha_gen_str = fecha_gen.strftime('%d/%m/%Y a las %H:%M')
        else:
            fecha_gen_str = datetime.now().strftime('%d/%m/%Y a las %H:%M')

        footer_text = f"Documento generado el {fecha_gen_str}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        story.append(footer_para)

        # Build PDF
        doc.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    async def generate_reporte_inventario_pdf(
        self,
        reporte_data: Dict[str, Any],
        config: Optional[ConfiguracionOut] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de inventario.

        Args:
            reporte_data: Datos del reporte de inventario (incluye filtros, estadísticas y grupos)
            config: Configuración de la empresa

        Returns:
            Bytes del PDF generado
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=60,
            bottomMargin=40
        )

        story = []

        # Logo (si existe)
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url)
                    if response.status_code == 200:
                        logo_bytes = io.BytesIO(response.content)
                        logo_img = Image(logo_bytes, width=2*inch, height=1*inch, kind='proportional')
                        story.append(logo_img)
                        story.append(Spacer(1, 12))
            except Exception as e:
                print(f"Error al obtener logo: {e}")

        # Título del reporte
        titulo = Paragraph("REPORTE DE INVENTARIO", self.styles['CustomTitle'])
        story.append(titulo)

        # Información de empresa
        if config and config.nombre_empresa:
            empresa_para = Paragraph(
                f"<b>{config.nombre_empresa}</b>",
                ParagraphStyle(
                    name='EmpresaInventarioStyle',
                    parent=self.styles['Normal'],
                    fontSize=14,
                    alignment=TA_CENTER,
                    textColor=colors.HexColor('#1e40af')
                )
            )
            story.append(empresa_para)
            story.append(Spacer(1, 20))

        # Fecha de generación
        estadisticas = reporte_data.get('estadisticas', {})
        fecha_gen = estadisticas.get('fecha_generacion')
        if isinstance(fecha_gen, str):
            fecha_gen_str = fecha_gen
        elif fecha_gen:
            fecha_gen_str = fecha_gen.strftime('%d/%m/%Y %H:%M')
        else:
            fecha_gen_str = datetime.now().strftime('%d/%m/%Y %H:%M')

        info_para = Paragraph(f"Generado: {fecha_gen_str}", self.styles['HeaderInfo'])
        story.append(info_para)
        story.append(Spacer(1, 20))

        # Filtros aplicados
        filtros_aplicados = reporte_data.get('filtros_aplicados', {})
        filtros_title = Paragraph("<b>Filtros Aplicados</b>", self.styles['Heading2'])
        story.append(filtros_title)
        story.append(Spacer(1, 10))

        filtros_data = []

        if filtros_aplicados.get('sucursal_id'):
            filtros_data.append([
                Paragraph("<b>Sucursal ID:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['sucursal_id']), self.styles['Normal'])
            ])

        if filtros_aplicados.get('tipo_id'):
            filtros_data.append([
                Paragraph("<b>Tipo ID:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['tipo_id']), self.styles['Normal'])
            ])

        if filtros_aplicados.get('clase_id'):
            filtros_data.append([
                Paragraph("<b>Clase ID:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['clase_id']), self.styles['Normal'])
            ])

        if filtros_aplicados.get('stock_minimo') is not None:
            filtros_data.append([
                Paragraph("<b>Stock Mínimo:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['stock_minimo']), self.styles['Normal'])
            ])

        if filtros_aplicados.get('stock_maximo') is not None:
            filtros_data.append([
                Paragraph("<b>Stock Máximo:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['stock_maximo']), self.styles['Normal'])
            ])

        if filtros_aplicados.get('solo_stock_bajo'):
            filtros_data.append([
                Paragraph("<b>Filtro:</b>", self.styles['Normal']),
                Paragraph("Solo productos con stock bajo", self.styles['Normal'])
            ])

        if filtros_aplicados.get('solo_sin_stock'):
            filtros_data.append([
                Paragraph("<b>Filtro:</b>", self.styles['Normal']),
                Paragraph("Solo productos sin stock", self.styles['Normal'])
            ])

        if filtros_aplicados.get('busqueda'):
            filtros_data.append([
                Paragraph("<b>Búsqueda:</b>", self.styles['Normal']),
                Paragraph(str(filtros_aplicados['busqueda']), self.styles['Normal'])
            ])

        agrupar_por = filtros_aplicados.get('agrupar_por', 'sucursal')
        filtros_data.append([
            Paragraph("<b>Agrupado Por:</b>", self.styles['Normal']),
            Paragraph(agrupar_por, self.styles['Normal'])
        ])

        if filtros_data:
            filtros_table = Table(filtros_data, colWidths=[2*inch, 4*inch])
            filtros_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f1f5f9')),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#334155')),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1'))
            ]))
            story.append(filtros_table)

        story.append(Spacer(1, 20))

        # Estadísticas generales
        stats_title = Paragraph("<b>Estadísticas Generales</b>", self.styles['Heading2'])
        story.append(stats_title)
        story.append(Spacer(1, 10))

        total_productos = estadisticas.get('total_productos', 0)
        total_unidades = estadisticas.get('total_unidades', 0)
        valor_total = float(estadisticas.get('valor_total_inventario', 0))
        prod_sin_stock = estadisticas.get('productos_sin_stock', 0)
        prod_stock_bajo = estadisticas.get('productos_stock_bajo', 0)
        prod_stock_normal = estadisticas.get('productos_stock_normal', 0)
        prod_stock_exceso = estadisticas.get('productos_stock_exceso', 0)
        prod_activos = estadisticas.get('productos_activos', 0)
        prod_inactivos = estadisticas.get('productos_inactivos', 0)

        stats_data = [
            [
                Paragraph("<b>Total Productos:</b>", self.styles['Normal']),
                Paragraph(str(total_productos), self.styles['Normal']),
                Paragraph("<b>Total Unidades:</b>", self.styles['Normal']),
                Paragraph(str(total_unidades), self.styles['Normal'])
            ],
            [
                Paragraph("<b>Valor Total:</b>", self.styles['Normal']),
                Paragraph(f"Q{valor_total:,.2f}",
                         ParagraphStyle(name='ValorStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#059669'), fontName='Helvetica-Bold')),
                Paragraph("<b>Productos Activos:</b>", self.styles['Normal']),
                Paragraph(str(prod_activos), self.styles['Normal'])
            ],
            [
                Paragraph("<b>Sin Stock:</b>", self.styles['Normal']),
                Paragraph(str(prod_sin_stock),
                         ParagraphStyle(name='SinStockStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#dc2626'))),
                Paragraph("<b>Stock Bajo:</b>", self.styles['Normal']),
                Paragraph(str(prod_stock_bajo),
                         ParagraphStyle(name='BajoStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#f59e0b')))
            ],
            [
                Paragraph("<b>Stock Normal:</b>", self.styles['Normal']),
                Paragraph(str(prod_stock_normal),
                         ParagraphStyle(name='NormalStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#059669'))),
                Paragraph("<b>Stock Exceso:</b>", self.styles['Normal']),
                Paragraph(str(prod_stock_exceso),
                         ParagraphStyle(name='ExcesoStyle', parent=self.styles['Normal'],
                                      textColor=colors.HexColor('#3b82f6')))
            ]
        ]

        stats_table = Table(stats_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#dbeafe')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#93c5fd'))
        ]))
        story.append(stats_table)
        story.append(Spacer(1, 20))

        # Salto de página antes de grupos
        story.append(PageBreak())

        # Grupos de productos
        grupos = reporte_data.get('grupos', [])
        for grupo in grupos:
            grupo_title = Paragraph(
                f"<b>{grupo.get('nombre_grupo', 'Grupo')}</b> - {grupo.get('total_productos', 0)} productos | "
                f"Total unidades: {grupo.get('total_unidades', 0)}",
                self.styles['Heading2']
            )
            story.append(grupo_title)

            if grupo.get('valor_total') is not None:
                valor_grupo = float(grupo['valor_total'])
                valor_para = Paragraph(
                    f"<b>Valor Total del Grupo:</b> Q{valor_grupo:,.2f}",
                    ParagraphStyle(name='ValorGrupoStyle', parent=self.styles['Normal'],
                                 fontSize=11, textColor=colors.HexColor('#059669'))
                )
                story.append(valor_para)

            story.append(Spacer(1, 10))

            # Tabla de productos del grupo
            productos_headers = ["Código", "Producto", "Tipo", "Cant.", "Estado", "P. Unit.", "Valor"]
            productos_data = [productos_headers]

            for producto in grupo.get('productos', []):
                # Truncar nombre si es muy largo
                nombre = producto.get('nombre', 'N/A')
                if len(nombre) > 25:
                    nombre = nombre[:22] + "..."

                # Estado stock con color
                estado_stock = producto.get('estado_stock', 'N/A')
                cantidad = producto.get('cantidad', 0)
                precio_unitario = float(producto.get('precio_unitario', 0))
                valor_total_prod = float(producto.get('valor_total', 0)) if producto.get('valor_total') else 0

                productos_data.append([
                    producto.get('codigo', 'N/A'),
                    nombre,
                    producto.get('tipo_nombre', 'N/A')[:15],
                    str(cantidad),
                    estado_stock,
                    f"Q{precio_unitario:,.2f}",
                    f"Q{valor_total_prod:,.2f}"
                ])

            productos_table = Table(
                productos_data,
                colWidths=[0.9*inch, 1.8*inch, 0.9*inch, 0.6*inch, 0.8*inch, 0.9*inch, 0.9*inch]
            )
            productos_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 3),
                ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')])
            ]))

            story.append(productos_table)
            story.append(Spacer(1, 20))

        # Footer
        story.append(Spacer(1, 20))
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        story.append(footer_para)

        # Build PDF
        doc.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes
    async def generate_pedido_pdf(
        self,
        pedido: Pedido,
        items: List[PedidoItem],
        cliente_nombre: Optional[str] = None,
        cliente_email: Optional[str] = None,
        config: Optional[ConfiguracionOut] = None
    ) -> bytes:
        """
        Generate PDF for a pedido (customer order) with details.

        Args:
            pedido: Pedido entity with order details
            items: List of PedidoItem with products
            cliente_nombre: Customer full name
            cliente_email: Customer email
            config: System configuration

        Returns:
            PDF bytes
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=40
        )

        # Build PDF content
        story = []

        # Header with logo
        story.extend(await self._build_pedido_header(pedido, config))

        # Company info from configuration
        story.extend(self._build_company_info(config))

        # Customer and order information
        story.extend(self._build_pedido_info(
            pedido, cliente_nombre, cliente_email
        ))

        # Products table
        story.extend(self._build_pedido_products_table(items))

        # Totals section
        story.extend(self._build_pedido_totals_section(pedido))

        # Payment information
        story.extend(self._build_pedido_payment_info(pedido))

        # Footer
        story.extend(self._build_pedido_footer())

        # Build PDF
        doc.build(story)

        pdf_bytes = buffer.getvalue()
        buffer.close()

        return pdf_bytes

    async def _build_pedido_header(self, pedido: Pedido, config: Optional[ConfiguracionOut] = None) -> List:
        """Build PDF header for pedido with logo from MinIO"""
        elements = []

        # Logo from MinIO if available
        if config and config.logo_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.get(config.logo_url, timeout=5.0)
                    if response.status_code == 200:
                        logo_buffer = io.BytesIO(response.content)
                        logo = Image(logo_buffer, width=2*inch, height=1*inch)
                        logo.hAlign = 'CENTER'
                        elements.append(logo)
                        elements.append(Spacer(1, 10))
            except Exception as e:
                print(f"Error al cargar logo desde MinIO: {e}")

        # Title
        title = Paragraph("COMPROBANTE DE PEDIDO", self.styles['CustomTitle'])
        elements.append(title)

        # Order number
        order_number = f"Pedido #{pedido.numero_pedido or pedido.id}"
        subtitle = Paragraph(order_number, self.styles['CustomSubtitle'])
        elements.append(subtitle)

        # Date info
        date_info = f"Fecha: {pedido.fecha_pedido.strftime('%d/%m/%Y %H:%M') if pedido.fecha_pedido else 'N/A'}"
        date_para = Paragraph(date_info, self.styles['HeaderInfo'])
        elements.append(date_para)

        elements.append(Spacer(1, 20))

        return elements

    def _build_pedido_info(
        self,
        pedido: Pedido,
        cliente_nombre: Optional[str],
        cliente_email: Optional[str]
    ) -> List:
        """Build pedido information section"""
        elements = []

        # Status badge
        estado_map = {
            'PENDIENTE': ('PENDIENTE', colors.HexColor('#eab308')),
            'PENDIENTE_VALIDACION': ('PENDIENTE VALIDACIÓN', colors.HexColor('#f97316')),
            'CONFIRMADO': ('CONFIRMADO', colors.HexColor('#10b981')),
            'EN_PREPARACION': ('EN PREPARACIÓN', colors.HexColor('#3b82f6')),
            'EN_CAMINO': ('EN CAMINO', colors.HexColor('#8b5cf6')),
            'ENTREGADO': ('ENTREGADO', colors.HexColor('#059669')),
            'CANCELADO': ('CANCELADO', colors.HexColor('#ef4444'))
        }

        estado_key = str(pedido.estado.value) if hasattr(pedido.estado, 'value') else str(pedido.estado)
        estado_display, estado_color = estado_map.get(estado_key, (estado_key, colors.gray))

        # Customer information
        info_data = [
            ['Estado:', estado_display],
            ['Cliente:', cliente_nombre or f'Cliente #{pedido.cliente_id}'],
        ]

        if cliente_email:
            info_data.append(['Email:', cliente_email])

        # Delivery information
        if pedido.datos_entrega:
            info_data.append(['Nombre de entrega:', pedido.datos_entrega.nombre])
            info_data.append(['Teléfono:', pedido.datos_entrega.telefono])
            info_data.append(['Dirección:', pedido.datos_entrega.direccion])
            if pedido.datos_entrega.comentarios:
                info_data.append(['Comentarios:', pedido.datos_entrega.comentarios])

        # Payment method
        metodo_pago_map = {
            'contraentrega': 'Pago contraentrega (efectivo)',
            'transferencia': 'Transferencia bancaria'
        }
        metodo_pago_value = pedido.metodo_pago.value if hasattr(pedido.metodo_pago, 'value') else str(pedido.metodo_pago)
        metodo_display = metodo_pago_map.get(metodo_pago_value, metodo_pago_value)
        info_data.append(['Método de pago:', metodo_display])

        info_table = Table(info_data, colWidths=[1.8*inch, 4*inch])
        info_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ]))

        elements.append(info_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_pedido_products_table(self, items: List[PedidoItem]) -> List:
        """Build products table for pedido"""
        elements = []

        # Section title
        title = Paragraph("PRODUCTOS", self.styles['Heading3'])
        elements.append(title)
        elements.append(Spacer(1, 10))

        # Table headers
        headers = ['Producto', 'Código', 'Cant.', 'Precio Unit.', 'Subtotal']

        # Table data
        table_data = [headers]

        for item in items:
            # Convert centavos to quetzales (divide by 100)
            precio_formatted = f"Q {item.precio_unitario / 100:,.2f}"
            total_formatted = f"Q {item.total / 100:,.2f}"

            row = [
                item.nombre_producto or 'N/A',
                item.codigo_producto or 'N/A',
                str(item.cantidad),
                precio_formatted,
                total_formatted
            ]
            table_data.append(row)

        # Create table
        products_table = Table(table_data, colWidths=[2.2*inch, 1.2*inch, 0.6*inch, 1*inch, 1*inch])
        products_table.setStyle(TableStyle([
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#334155')),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

            # Data styling
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (2, 1), (-1, -1), 'CENTER'),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),

            # Grid
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),

            # Padding
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),

            # Alternating row colors
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ]))

        elements.append(products_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_pedido_totals_section(self, pedido: Pedido) -> List:
        """Build totals summary section for pedido"""
        elements = []

        # Totals data (convert centavos to quetzales)
        totals_data = []

        if pedido.subtotal:
            totals_data.append(['Subtotal:', f"Q {pedido.subtotal / 100:,.2f}"])

        if pedido.costo_envio and pedido.costo_envio > 0:
            totals_data.append(['Costo de envío:', f"Q {pedido.costo_envio / 100:,.2f}"])
        else:
            totals_data.append(['Costo de envío:', 'GRATIS'])

        if pedido.descuentos and pedido.descuentos > 0:
            totals_data.append(['Descuentos:', f"-Q {pedido.descuentos / 100:,.2f}"])

        if pedido.impuestos and pedido.impuestos > 0:
            totals_data.append(['Impuestos:', f"Q {pedido.impuestos / 100:,.2f}"])

        totals_data.append(['TOTAL:', f"Q {pedido.total / 100:,.2f}"])

        # Create totals table
        totals_table = Table(totals_data, colWidths=[1.5*inch, 1.5*inch], hAlign='RIGHT')
        totals_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -2), 'Helvetica'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -2), 10),
            ('FONTSIZE', (0, -1), (-1, -1), 14),
            ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1f2937')),
            ('LINEBELOW', (0, -1), (-1, -1), 2, colors.HexColor('#374151')),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))

        elements.append(totals_table)
        elements.append(Spacer(1, 30))

        return elements

    def _build_pedido_payment_info(self, pedido: Pedido) -> List:
        """Build payment information section"""
        elements = []

        metodo_pago_value = pedido.metodo_pago.value if hasattr(pedido.metodo_pago, 'value') else str(pedido.metodo_pago)

        # Payment instructions based on method
        if metodo_pago_value == 'contraentrega':
            title = Paragraph("<b>Información de Pago</b>", self.styles['Heading3'])
            elements.append(title)
            elements.append(Spacer(1, 10))

            info_text = """
            <b>Pago contraentrega:</b><br/>
            • Pagarás en efectivo cuando recibas tu pedido<br/>
            • Ten preparado el monto exacto de preferencia<br/>
            • El repartidor te entregará tu comprobante de pago
            """
            info_para = Paragraph(info_text, self.styles['Normal'])
            elements.append(info_para)
            elements.append(Spacer(1, 20))

        elif metodo_pago_value == 'transferencia':
            title = Paragraph("<b>Información de Pago - Transferencia Bancaria</b>", self.styles['Heading3'])
            elements.append(title)
            elements.append(Spacer(1, 10))

            estado_value = pedido.estado.value if hasattr(pedido.estado, 'value') else str(pedido.estado)

            if estado_value == 'PENDIENTE_VALIDACION':
                info_text = """
                <b>Estado:</b> Pendiente de validación de pago<br/>
                Hemos recibido tu comprobante de transferencia y lo estamos validando.<br/>
                Te contactaremos en las próximas 24-48 horas.
                """
            elif estado_value == 'CONFIRMADO':
                info_text = """
                <b>Estado:</b> Pago confirmado<br/>
                Tu pago ha sido validado exitosamente. Comenzaremos a preparar tu pedido.
                """
            else:
                info_text = """
                <b>Estado:</b> Pendiente de pago<br/>
                Por favor realiza la transferencia y sube tu comprobante para procesar el pedido.
                """

            info_para = Paragraph(info_text, self.styles['Normal'])
            elements.append(info_para)
            elements.append(Spacer(1, 20))

        return elements

    def _build_pedido_footer(self) -> List:
        """Build PDF footer for pedido"""
        elements = []

        # Important notes
        notes_title = Paragraph("<b>Notas Importantes</b>", self.styles['Heading3'])
        elements.append(notes_title)
        elements.append(Spacer(1, 10))

        notes_text = """
        • Este comprobante es un documento de confirmación de tu pedido<br/>
        • Te contactaremos para coordinar la entrega<br/>
        • Tiempo estimado de entrega: 2-4 días hábiles<br/>
        • Para cualquier consulta, comunícate con nosotros
        """
        notes_para = Paragraph(notes_text, self.styles['Normal'])
        elements.append(notes_para)

        elements.append(Spacer(1, 30))

        # Footer text
        footer_text = f"Documento generado el {datetime.now().strftime('%d/%m/%Y a las %H:%M')}"
        footer_para = Paragraph(footer_text, self.styles['HeaderInfo'])
        elements.append(footer_para)

        elements.append(Spacer(1, 10))

        # Thank you message
        thank_you = Paragraph("¡Gracias por tu compra!", self.styles['CustomSubtitle'])
        elements.append(thank_you)

        return elements
