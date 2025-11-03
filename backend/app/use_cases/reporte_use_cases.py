"""
Use cases para generación de reportes en PDF.
"""

from datetime import datetime, date
from typing import Optional, List, Dict, Any
from collections import defaultdict
import calendar

from app.domain.repositories.cliente_repository import ClienteRepository
from app.domain.repositories.venta_repository import VentaRepository
from app.domain.repositories.branch_repository import BranchRepository
from app.domain.repositories.user_repository import UserRepository
from app.schemas.cliente import (
    ReporteClientesFiltros,
    ClienteReporteItem,
    ReporteClientesEstadisticas,
    ReporteClientesGrupo,
    ReporteClientesResponse
)
from app.schemas.venta import (
    ReporteVentasFiltros,
    VentaReporteItem,
    DetalleVentaReporteItem,
    ReporteVentasEstadisticas,
    ReporteVentasGrupo,
    ReporteVentasResponse
)
from app.schemas.configuracion import ConfiguracionOut
from app.infrastructure.services.pdf_service import PDFService
from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
from decimal import Decimal


class ReporteClientesUseCases:
    """
    Casos de uso para el reporte de clientes.
    """

    def __init__(
        self,
        cliente_repo: ClienteRepository,
        branch_repo: BranchRepository,
        user_repo: UserRepository,
        pdf_service: PDFService,
        config_use_cases: ConfiguracionUseCases
    ):
        self.cliente_repo = cliente_repo
        self.branch_repo = branch_repo
        self.user_repo = user_repo
        self.pdf_service = pdf_service
        self.config_use_cases = config_use_cases

    async def generar_reporte_clientes(
        self,
        filtros: ReporteClientesFiltros,
        usuario_id: Optional[int] = None
    ) -> ReporteClientesResponse:
        """
        Genera el reporte de clientes con los filtros aplicados.

        Args:
            filtros: Filtros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            ReporteClientesResponse con datos agrupados y estadísticas
        """
        # Obtener clientes con filtros
        clientes = await self.cliente_repo.get_clientes_para_reporte(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            estado=filtros.estado,
            busqueda=filtros.busqueda
        )

        # Obtener nombre de sucursales (cache para evitar múltiples queries)
        sucursales_cache = {}
        for cliente in clientes:
            if cliente.sucursal_id and cliente.sucursal_id not in sucursales_cache:
                sucursal = await self.branch_repo.get_by_id(cliente.sucursal_id)
                if sucursal:
                    sucursales_cache[cliente.sucursal_id] = sucursal.name
                else:
                    sucursales_cache[cliente.sucursal_id] = "Sin asignar"

        # Convertir clientes a items de reporte
        items_reporte = []
        for cliente in clientes:
            sucursal_nombre = None
            if cliente.sucursal_id:
                sucursal_nombre = sucursales_cache.get(cliente.sucursal_id, "Sin asignar")

            item = ClienteReporteItem(
                codigo=cliente.codigo,
                nombre_completo=cliente.nombre_completo,
                email=cliente.email,
                telefono=cliente.telefono,
                direccion=None,  # No hay campo dirección en Cliente
                fecha_registro=cliente.created_at,
                estado="Activo" if cliente.is_status else "Inactivo",
                sucursal=sucursal_nombre
            )
            items_reporte.append(item)

        # Generar estadísticas
        estadisticas = ReporteClientesEstadisticas(
            total_clientes=len(items_reporte),
            clientes_activos=sum(1 for c in clientes if c.is_status),
            clientes_inactivos=sum(1 for c in clientes if not c.is_status),
            clientes_con_email=sum(1 for c in clientes if c.email),
            fecha_generacion=datetime.now()
        )

        # Agrupar según criterio
        grupos = self._agrupar_clientes(items_reporte, filtros.agrupar_por or "sucursal")

        return ReporteClientesResponse(
            filtros_aplicados=filtros,
            estadisticas=estadisticas,
            grupos=grupos
        )

    def _agrupar_clientes(
        self,
        items: List[ClienteReporteItem],
        criterio: str
    ) -> List[ReporteClientesGrupo]:
        """
        Agrupa los clientes según el criterio especificado.

        Args:
            items: Lista de items de reporte
            criterio: Criterio de agrupación (sucursal, estado, mes_registro, ninguno)

        Returns:
            Lista de grupos
        """
        if criterio == "ninguno":
            # Sin agrupación, todo en un solo grupo
            return [
                ReporteClientesGrupo(
                    nombre_grupo="Todos los Clientes",
                    total_clientes=len(items),
                    clientes=items
                )
            ]

        # Crear grupos
        grupos_dict: Dict[str, List[ClienteReporteItem]] = defaultdict(list)

        for item in items:
            if criterio == "sucursal":
                grupo_nombre = item.sucursal or "Sin Sucursal"
            elif criterio == "estado":
                grupo_nombre = item.estado
            elif criterio == "mes_registro":
                mes_num = item.fecha_registro.month
                anio = item.fecha_registro.year
                mes_nombre = calendar.month_name[mes_num]
                grupo_nombre = f"{mes_nombre} {anio}"
            else:
                grupo_nombre = "Otros"

            grupos_dict[grupo_nombre].append(item)

        # Convertir a lista de ReporteClientesGrupo
        grupos = []
        for nombre_grupo, clientes in sorted(grupos_dict.items()):
            grupos.append(
                ReporteClientesGrupo(
                    nombre_grupo=nombre_grupo,
                    total_clientes=len(clientes),
                    clientes=clientes
                )
            )

        return grupos

    async def generar_pdf_reporte_clientes(
        self,
        filtros: ReporteClientesFiltros,
        usuario_id: Optional[int] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de clientes.

        Args:
            filtros: Filtros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            Bytes del PDF generado
        """
        # Obtener datos del reporte
        reporte = await self.generar_reporte_clientes(filtros, usuario_id)

        # Obtener configuración para el PDF
        config_entity = await self.config_use_cases.get_configuracion()

        # Convertir entidad a schema ConfiguracionOut
        config = ConfiguracionOut.model_validate(config_entity)

        # Obtener nombre del usuario
        usuario_nombre = None
        if usuario_id:
            usuario = await self.user_repo.get_by_id(usuario_id)
            if usuario:
                usuario_nombre = f"{usuario.first_name} {usuario.last_name}"

        # Generar PDF
        pdf_bytes = await self.pdf_service.generate_reporte_clientes_pdf(
            reporte=reporte,
            config=config,
            usuario_generador=usuario_nombre
        )

        return pdf_bytes


class ReporteVentasUseCases:
    """
    Casos de uso para el reporte de ventas.
    """

    def __init__(
        self,
        venta_repo: VentaRepository,
        branch_repo: BranchRepository,
        user_repo: UserRepository,
        pdf_service: PDFService,
        config_use_cases: ConfiguracionUseCases
    ):
        self.venta_repo = venta_repo
        self.branch_repo = branch_repo
        self.user_repo = user_repo
        self.pdf_service = pdf_service
        self.config_use_cases = config_use_cases

    async def generar_reporte_ventas(
        self,
        filtros: ReporteVentasFiltros,
        usuario_id: Optional[int] = None
    ) -> ReporteVentasResponse:
        """
        Genera el reporte de ventas con los filtros aplicados.

        Args:
            filtros: Filtros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            ReporteVentasResponse con datos agrupados y estadísticas
        """
        # Obtener ventas con filtros
        ventas = await self.venta_repo.get_ventas_para_reporte(
            fecha_desde=filtros.fecha_desde,
            fecha_hasta=filtros.fecha_hasta,
            estado=filtros.estado.value if filtros.estado else None,
            tipo_venta=filtros.tipo_venta.value if filtros.tipo_venta else None,
            origen_venta=filtros.origen_venta.value if filtros.origen_venta else None,
            sucursal_id=filtros.sucursal_id,
            vendedor_id=filtros.vendedor_id,
            incluir_detalles=filtros.incluir_detalles
        )

        # Convertir ventas a items de reporte
        items_reporte = []
        for venta in ventas:
            # Usar los datos relacionados que vienen en la metadata de la entidad
            cliente_nombre = getattr(venta, '_cliente_nombre', "Cliente Desconocido")
            vendedor_nombre = getattr(venta, '_vendedor_nombre', "Vendedor Desconocido")
            sucursal_nombre = getattr(venta, '_sucursal_nombre', "Sucursal Desconocida")

            # Convertir detalles si están incluidos
            detalles_items = []
            if filtros.incluir_detalles and hasattr(venta, '_detalles_info'):
                for detalle_info in venta._detalles_info:
                    detalle_item = DetalleVentaReporteItem(
                        producto_nombre=detalle_info['producto_nombre'],
                        cantidad=detalle_info['cantidad'],
                        precio_unitario=detalle_info['precio_unitario'],
                        descuento=detalle_info['descuento'],
                        subtotal=detalle_info['subtotal']
                    )
                    detalles_items.append(detalle_item)

            # Crear item de venta
            item = VentaReporteItem(
                numero_venta=venta.numero_venta,
                fecha_venta=venta.fecha_venta,
                cliente_nombre=cliente_nombre,
                vendedor_nombre=vendedor_nombre,
                sucursal_nombre=sucursal_nombre,
                tipo_venta=venta.tipo_venta.value,
                estado=venta.estado.value,
                subtotal=venta.subtotal,
                total_descuento=venta.total_descuento or Decimal("0"),
                total_impuesto=venta.total_impuesto or Decimal("0"),
                total=venta.total,
                detalles=detalles_items if filtros.incluir_detalles else None
            )
            items_reporte.append(item)

        # Generar estadísticas
        total_ventas = len(items_reporte)
        monto_total = sum(item.total for item in items_reporte)
        monto_descuentos = sum(item.total_descuento for item in items_reporte)
        monto_impuestos = sum(item.total_impuesto for item in items_reporte)
        promedio_venta = monto_total / total_ventas if total_ventas > 0 else Decimal("0")

        # Ventas por estado
        ventas_por_estado = defaultdict(int)
        for item in items_reporte:
            ventas_por_estado[item.estado] += 1

        # Ventas por tipo
        ventas_por_tipo = defaultdict(int)
        for item in items_reporte:
            ventas_por_tipo[item.tipo_venta] += 1

        estadisticas = ReporteVentasEstadisticas(
            total_ventas=total_ventas,
            monto_total=monto_total,
            monto_descuentos=monto_descuentos,
            monto_impuestos=monto_impuestos,
            promedio_venta=promedio_venta,
            ventas_por_estado=dict(ventas_por_estado),
            ventas_por_tipo=dict(ventas_por_tipo),
            fecha_generacion=datetime.now()
        )

        # Agrupar según criterio
        grupos = self._agrupar_ventas(items_reporte, filtros.agrupar_por)

        return ReporteVentasResponse(
            filtros_aplicados=filtros,
            estadisticas=estadisticas,
            grupos=grupos
        )

    def _agrupar_ventas(
        self,
        items: List[VentaReporteItem],
        criterio: str
    ) -> List[ReporteVentasGrupo]:
        """
        Agrupa las ventas según el criterio especificado.

        Args:
            items: Lista de items de reporte
            criterio: Criterio de agrupación (fecha, mes, vendedor, sucursal, tipo, estado, ninguno)

        Returns:
            Lista de grupos
        """
        if criterio == "ninguno":
            # Sin agrupación, todo en un solo grupo
            total = sum(item.total for item in items)
            return [
                ReporteVentasGrupo(
                    nombre_grupo="Todas las Ventas",
                    total_ventas=len(items),
                    monto_total=total,
                    ventas=items
                )
            ]

        # Crear grupos
        grupos_dict: Dict[str, List[VentaReporteItem]] = defaultdict(list)

        for item in items:
            if criterio == "fecha":
                grupo_nombre = item.fecha_venta.strftime("%Y-%m-%d")
            elif criterio == "mes":
                mes_num = item.fecha_venta.month
                anio = item.fecha_venta.year
                mes_nombre = calendar.month_name[mes_num]
                grupo_nombre = f"{mes_nombre} {anio}"
            elif criterio == "vendedor":
                grupo_nombre = item.vendedor_nombre
            elif criterio == "sucursal":
                grupo_nombre = item.sucursal_nombre
            elif criterio == "tipo":
                grupo_nombre = item.tipo_venta
            elif criterio == "estado":
                grupo_nombre = item.estado
            else:
                grupo_nombre = "Otros"

            grupos_dict[grupo_nombre].append(item)

        # Convertir a lista de ReporteVentasGrupo
        grupos = []
        for nombre_grupo, ventas in sorted(grupos_dict.items()):
            monto_total = sum(v.total for v in ventas)
            grupos.append(
                ReporteVentasGrupo(
                    nombre_grupo=nombre_grupo,
                    total_ventas=len(ventas),
                    monto_total=monto_total,
                    ventas=ventas
                )
            )

        return grupos

    async def generar_pdf_reporte_ventas(
        self,
        filtros: ReporteVentasFiltros,
        usuario_id: Optional[int] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de ventas.

        Args:
            filtros: Filtros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            Bytes del PDF generado
        """
        # Obtener datos del reporte
        reporte = await self.generar_reporte_ventas(filtros, usuario_id)

        # Obtener configuración para el PDF
        config_entity = await self.config_use_cases.get_configuracion()

        # Convertir entidad a schema ConfiguracionOut
        config = ConfiguracionOut.model_validate(config_entity)

        # Obtener nombre del usuario
        usuario_nombre = None
        if usuario_id:
            usuario = await self.user_repo.get_by_id(usuario_id)
            if usuario:
                usuario_nombre = f"{usuario.first_name} {usuario.last_name}"

        # Generar PDF
        pdf_bytes = await self.pdf_service.generate_reporte_ventas_pdf(
            reporte=reporte,
            config=config,
            usuario_generador=usuario_nombre
        )

        return pdf_bytes


class ReporteInventarioUseCases:
    """
    Casos de uso para el reporte de inventario.
    """

    def __init__(
        self,
        producto_stock_repo,
        branch_repo: BranchRepository,
        user_repo: UserRepository,
        pdf_service: PDFService,
        config_use_cases: ConfiguracionUseCases
    ):
        self.producto_stock_repo = producto_stock_repo
        self.branch_repo = branch_repo
        self.user_repo = user_repo
        self.pdf_service = pdf_service
        self.config_use_cases = config_use_cases

    async def generar_reporte_inventario(
        self,
        filtros,
        usuario_id: Optional[int] = None
    ):
        """
        Genera el reporte de inventario con los filtros aplicados.

        Args:
            filtros: ReporteInventarioFiltros con los filtros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            ReporteInventarioResponse con datos agrupados y estadísticas
        """
        from app.schemas.inventario import (
            ProductoInventarioItem,
            ReporteInventarioEstadisticas,
            ReporteInventarioGrupo,
            ReporteInventarioResponse
        )

        # Obtener datos de inventario con filtros
        inventario_data = await self.producto_stock_repo.get_inventario_para_reporte(
            sucursal_id=filtros.sucursal_id,
            tipo_id=filtros.tipo_id,
            clase_id=filtros.clase_id,
            stock_minimo=filtros.stock_minimo,
            stock_maximo=filtros.stock_maximo,
            solo_stock_bajo=filtros.solo_stock_bajo,
            solo_sin_stock=filtros.solo_sin_stock,
            estado=filtros.estado,
            busqueda=filtros.busqueda
        )

        # Convertir a items de reporte
        items_reporte = []
        for item_data in inventario_data:
            item = ProductoInventarioItem(
                producto_id=item_data['producto_id'],
                codigo=item_data['codigo'],
                nombre=item_data['nombre'],
                marca=item_data['marca'],
                modelo=item_data['modelo'],
                tipo_nombre=item_data['tipo_nombre'],
                clase_nombre=item_data['clase_nombre'],
                cantidad=item_data['cantidad'],
                stock_minimo=item_data['stock_minimo'],
                stock_maximo=item_data['stock_maximo'],
                estado_stock=item_data['estado_stock'],
                precio_unitario=item_data['precio_unitario'],
                valor_total=item_data['valor_total'] if filtros.incluir_valorizado else None,
                sucursal_id=item_data['sucursal_id'],
                sucursal_nombre=item_data['sucursal_nombre'],
                is_status=item_data['is_status']
            )
            items_reporte.append(item)

        # Calcular estadísticas
        total_productos = len(items_reporte)
        total_unidades = sum(item.cantidad for item in items_reporte)
        valor_total_inventario = sum(
            item.valor_total for item in items_reporte if item.valor_total
        ) if filtros.incluir_valorizado else Decimal("0")

        productos_sin_stock = sum(1 for item in items_reporte if item.estado_stock == "SIN_STOCK")
        productos_stock_bajo = sum(1 for item in items_reporte if item.estado_stock == "BAJO")
        productos_stock_normal = sum(1 for item in items_reporte if item.estado_stock == "NORMAL")
        productos_stock_exceso = sum(1 for item in items_reporte if item.estado_stock == "EXCESO")

        productos_activos = sum(1 for item in items_reporte if item.is_status)
        productos_inactivos = sum(1 for item in items_reporte if not item.is_status)

        estadisticas = ReporteInventarioEstadisticas(
            total_productos=total_productos,
            total_unidades=total_unidades,
            valor_total_inventario=valor_total_inventario,
            productos_sin_stock=productos_sin_stock,
            productos_stock_bajo=productos_stock_bajo,
            productos_stock_normal=productos_stock_normal,
            productos_stock_exceso=productos_stock_exceso,
            productos_activos=productos_activos,
            productos_inactivos=productos_inactivos,
            fecha_generacion=datetime.now()
        )

        # Agrupar según criterio
        grupos = self._agrupar_inventario(items_reporte, filtros.agrupar_por, filtros.incluir_valorizado)

        return ReporteInventarioResponse(
            filtros_aplicados=filtros,
            estadisticas=estadisticas,
            grupos=grupos
        )

    def _agrupar_inventario(
        self,
        items: List,
        criterio: str,
        incluir_valorizado: bool
    ) -> List:
        """
        Agrupa los productos según el criterio especificado.

        Args:
            items: Lista de ProductoInventarioItem
            criterio: Criterio de agrupación (sucursal, tipo, clase, estado_stock, ninguno)
            incluir_valorizado: Si se incluye valorización

        Returns:
            Lista de ReporteInventarioGrupo
        """
        from app.schemas.inventario import ReporteInventarioGrupo

        if criterio == "ninguno":
            # Sin agrupación, todo en un solo grupo
            total_valor = sum(item.valor_total for item in items if item.valor_total) if incluir_valorizado else None
            return [
                ReporteInventarioGrupo(
                    nombre_grupo="Todos los Productos",
                    total_productos=len(items),
                    total_unidades=sum(item.cantidad for item in items),
                    valor_total=total_valor,
                    productos=items
                )
            ]

        # Crear grupos
        grupos_dict: Dict[str, List] = defaultdict(list)

        for item in items:
            if criterio == "sucursal":
                grupo_nombre = item.sucursal_nombre
            elif criterio == "tipo":
                grupo_nombre = item.tipo_nombre
            elif criterio == "clase":
                grupo_nombre = item.clase_nombre
            elif criterio == "estado_stock":
                grupo_nombre = item.estado_stock
            else:
                grupo_nombre = "Otros"

            grupos_dict[grupo_nombre].append(item)

        # Convertir a lista de ReporteInventarioGrupo
        grupos = []
        for nombre_grupo, productos in sorted(grupos_dict.items()):
            total_unidades = sum(p.cantidad for p in productos)
            total_valor = sum(p.valor_total for p in productos if p.valor_total) if incluir_valorizado else None

            grupos.append(
                ReporteInventarioGrupo(
                    nombre_grupo=nombre_grupo,
                    total_productos=len(productos),
                    total_unidades=total_unidades,
                    valor_total=total_valor,
                    productos=productos
                )
            )

        return grupos

    async def generar_pdf_reporte_inventario(
        self,
        filtros,
        usuario_id: Optional[int] = None
    ) -> bytes:
        """
        Genera el PDF del reporte de inventario.

        Args:
            filtros: ReporteInventarioFiltros para el reporte
            usuario_id: ID del usuario que genera el reporte

        Returns:
            Bytes del PDF generado
        """
        from app.schemas.configuracion import ConfiguracionOut

        # Obtener datos del reporte
        reporte = await self.generar_reporte_inventario(filtros, usuario_id)

        # Obtener configuración para el PDF
        config_entity = await self.config_use_cases.get_configuracion()

        # Convertir entidad a schema ConfiguracionOut
        config = ConfiguracionOut.model_validate(config_entity)

        # Obtener nombre del usuario
        usuario_nombre = None
        if usuario_id:
            usuario = await self.user_repo.get_by_id(usuario_id)
            if usuario:
                usuario_nombre = f"{usuario.first_name} {usuario.last_name}"

        # Generar PDF
        pdf_bytes = await self.pdf_service.generate_reporte_inventario_pdf(
            reporte=reporte,
            config=config,
            usuario_generador=usuario_nombre
        )

        return pdf_bytes
