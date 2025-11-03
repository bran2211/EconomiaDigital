from abc import abstractmethod
from typing import Optional, List, Dict, Any, Tuple
from decimal import Decimal

from app.domain.entities.proveedor import (
    Proveedor, 
    ProveedorContacto, 
    ProveedorDireccion, 
    ProveedorBanco,
    CategoriaProveedorEnum,
    TerminoPagoEnum,
    TipoPersonaEnum
)
from app.domain.repositories.base import BaseRepository


class EstadoCuentaDTO:
    """DTO para el estado de cuenta de un proveedor"""
    def __init__(
        self,
        proveedor_id: int,
        saldo_actual: Decimal,
        limite_credito: Decimal,
        disponible: Decimal,
        facturas_abiertas: int,
        facturas_vencidas: int,
        dias_promedio_pago: float,
        total_comprado_mes: Decimal,
        total_comprado_anio: Decimal
    ):
        self.proveedor_id = proveedor_id
        self.saldo_actual = saldo_actual
        self.limite_credito = limite_credito
        self.disponible = disponible
        self.facturas_abiertas = facturas_abiertas
        self.facturas_vencidas = facturas_vencidas
        self.dias_promedio_pago = dias_promedio_pago
        self.total_comprado_mes = total_comprado_mes
        self.total_comprado_anio = total_comprado_anio


class ProveedorRepository(BaseRepository[Proveedor]):
    """
    Interface del repositorio para Proveedor.
    
    Define las operaciones específicas para la gestión de proveedores,
    incluyendo búsquedas por campos únicos, filtros avanzados, soft delete,
    activación/desactivación, bloqueo/desbloqueo, gestión de crédito,
    relaciones con sucursales y estado de cuenta.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete (soft), get_all ya están definidas
    
    # ========================
    # Búsquedas por campos únicos
    # ========================
    
    @abstractmethod
    async def get_by_id_include_deleted(self, proveedor_id: int) -> Optional[Proveedor]:
        """Busca un proveedor por ID incluyendo los eliminados (para restore)"""
        pass
    
    @abstractmethod
    async def get_by_codigo(self, codigo: str) -> Optional[Proveedor]:
        """Busca un proveedor por su código único"""
        pass

    @abstractmethod
    async def get_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> Optional[Proveedor]:
        """Busca un proveedor por NIT. exclude_id para validaciones de actualización"""
        pass

    @abstractmethod
    async def get_by_email(self, email: str, exclude_id: Optional[int] = None) -> Optional[Proveedor]:
        """Busca un proveedor por email. exclude_id para validaciones de actualización"""
        pass

    # ========================
    # Validaciones de unicidad
    # ========================

    @abstractmethod
    async def exists_by_codigo(self, codigo: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el código dado"""
        pass

    @abstractmethod
    async def exists_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el NIT dado"""
        pass

    @abstractmethod
    async def exists_by_email(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un proveedor con el email dado"""
        pass

    # ========================
    # Generación automática de códigos
    # ========================

    @abstractmethod
    async def generate_codigo(self) -> str:
        """
        Genera automáticamente un código único para el proveedor.
        Formato: PROV-YYYYMM-#### (ej: PROV-202409-0001)
        """
        pass

    # ========================
    # Búsqueda avanzada y filtros
    # ========================

    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        activo: Optional[bool] = None,
        bloqueado: Optional[bool] = None,
        categoria: Optional[CategoriaProveedorEnum] = None,
        termino_pago: Optional[TerminoPagoEnum] = None,
        credito_habilitado: Optional[bool] = None,
        tipo_persona: Optional[TipoPersonaEnum] = None,
        dias_credito_min: Optional[int] = None,
        dias_credito_max: Optional[int] = None,
        limite_credito_min: Optional[Decimal] = None,
        limite_credito_max: Optional[Decimal] = None,
        rating_min: Optional[int] = None,
        rating_max: Optional[int] = None,
        sucursal_id: Optional[int] = None,
        pais: Optional[str] = None,
        departamento: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "asc"
    ) -> Tuple[List[Proveedor], int, bool, bool]:
        """
        Búsqueda paginada de proveedores con filtros múltiples.
        
        Args:
            page: Número de página
            limit: Límite de resultados por página
            search: Búsqueda por código, nombre_legal, nombre_comercial, nit, email
            activo: Filtrar por estado activo
            bloqueado: Filtrar por estado bloqueado
            categoria: Filtrar por categoría
            termino_pago: Filtrar por término de pago
            credito_habilitado: Filtrar por crédito habilitado
            tipo_persona: Filtrar por tipo de persona
            dias_credito_min/max: Rango de días de crédito
            limite_credito_min/max: Rango de límite de crédito
            rating_min/max: Rango de rating
            sucursal_id: Filtrar por sucursal asignada
            pais: Filtrar por país
            departamento: Filtrar por departamento
            sort_by: Campo para ordenar (nombre_legal, codigo, rating, saldo_actual, etc.)
            sort_order: Orden (asc, desc)
        
        Returns:
            Tupla con (proveedores, total, has_next, has_prev)
        """
        pass

    @abstractmethod
    async def search_proveedores(
        self,
        query: str,
        limit: int = 10,
        include_contactos: bool = True
    ) -> List[Proveedor]:
        """
        Búsqueda rápida de proveedores por texto.
        Busca en: codigo, nombre_legal, nombre_comercial, nit, email, telefono,
        contactos.nombre, contactos.email (si include_contactos=True)
        """
        pass

    # ========================
    # Soft delete y restore
    # ========================

    @abstractmethod
    async def soft_delete(self, proveedor_id: int, deleted_by: Optional[int] = None) -> bool:
        """
        Marca el proveedor como eliminado (soft delete).
        Valida que no tenga saldo pendiente o facturas abiertas.
        """
        pass

    @abstractmethod
    async def restore(self, proveedor_id: int, updated_by: Optional[int] = None) -> bool:
        """Restaura un proveedor eliminado"""
        pass

    @abstractmethod
    async def get_deleted_proveedores(
        self,
        page: int = 1,
        limit: int = 20
    ) -> Tuple[List[Proveedor], int]:
        """Lista proveedores eliminados para posible restauración"""
        pass

    # ========================
    # Activación/Desactivación y Bloqueo/Desbloqueo
    # ========================

    @abstractmethod
    async def set_activo(
        self,
        proveedor_id: int,
        activo: bool,
        updated_by: Optional[int] = None
    ) -> bool:
        """Activa o desactiva un proveedor"""
        pass

    @abstractmethod
    async def set_bloqueado(
        self,
        proveedor_id: int,
        bloqueado: bool,
        updated_by: Optional[int] = None
    ) -> bool:
        """Bloquea o desbloquea un proveedor para nuevas operaciones"""
        pass

    # ========================
    # Validaciones de negocio
    # ========================

    @abstractmethod
    async def has_open_invoices(self, proveedor_id: int) -> bool:
        """Verifica si el proveedor tiene facturas abiertas"""
        pass

    @abstractmethod
    async def get_saldo_actual(self, proveedor_id: int) -> Decimal:
        """Obtiene el saldo actual del proveedor"""
        pass

    @abstractmethod
    async def can_be_deleted(self, proveedor_id: int) -> Tuple[bool, str]:
        """
        Verifica si el proveedor puede ser eliminado.
        Returns: (puede_eliminar, razon_si_no_puede)
        """
        pass

    # ========================
    # Estado de cuenta
    # ========================

    @abstractmethod
    async def get_estado_cuenta(self, proveedor_id: int) -> Optional[EstadoCuentaDTO]:
        """
        Obtiene el estado de cuenta completo del proveedor:
        - Saldo actual
        - Límite de crédito y disponible
        - Número de facturas abiertas y vencidas
        - Promedio de días de pago
        - Totales comprados (mes y año)
        """
        pass

    # ========================
    # Gestión de contactos
    # ========================

    @abstractmethod
    async def ensure_single_contacto_principal(self, proveedor_id: int) -> None:
        """
        Garantiza que solo hay un contacto principal por proveedor.
        Si hay múltiples, deja solo el más reciente como principal.
        """
        pass

    @abstractmethod
    async def validate_contacto_email_unique(
        self,
        proveedor_id: int,
        email: str,
        exclude_contacto_id: Optional[int] = None
    ) -> bool:
        """Valida que el email del contacto sea único dentro del proveedor"""
        pass

    # ========================
    # Relaciones con sucursales
    # ========================

    @abstractmethod
    async def link_to_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int,
        condiciones_especiales: Optional[str] = None,
        dias_visita: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Asocia un proveedor a una sucursal con condiciones especiales"""
        pass

    @abstractmethod
    async def unlink_from_sucursal(
        self,
        proveedor_id: int,
        sucursal_id: int
    ) -> bool:
        """Desasocia un proveedor de una sucursal"""
        pass

    @abstractmethod
    async def get_sucursales_by_proveedor(self, proveedor_id: int) -> List[Dict[str, Any]]:
        """Obtiene las sucursales asociadas al proveedor"""
        pass

    @abstractmethod
    async def get_proveedores_by_sucursal(self, sucursal_id: int) -> List[Proveedor]:
        """Obtiene los proveedores que atienden una sucursal"""
        pass

    # ========================
    # Gestión de subentidades
    # ========================

    @abstractmethod
    async def add_contacto(
        self,
        proveedor_id: int,
        contacto: ProveedorContacto
    ) -> ProveedorContacto:
        """Agrega un contacto al proveedor"""
        pass

    @abstractmethod
    async def update_contacto(
        self,
        contacto_id: int,
        contacto_data: Dict[str, Any]
    ) -> Optional[ProveedorContacto]:
        """Actualiza un contacto"""
        pass

    @abstractmethod
    async def delete_contacto(self, contacto_id: int) -> bool:
        """Elimina un contacto"""
        pass

    @abstractmethod
    async def add_direccion(
        self,
        proveedor_id: int,
        direccion: ProveedorDireccion
    ) -> ProveedorDireccion:
        """Agrega una dirección al proveedor"""
        pass

    @abstractmethod
    async def update_direccion(
        self,
        direccion_id: int,
        direccion_data: Dict[str, Any]
    ) -> Optional[ProveedorDireccion]:
        """Actualiza una dirección"""
        pass

    @abstractmethod
    async def delete_direccion(self, direccion_id: int) -> bool:
        """Elimina una dirección"""
        pass

    @abstractmethod
    async def add_banco(
        self,
        proveedor_id: int,
        banco: ProveedorBanco
    ) -> ProveedorBanco:
        """Agrega una cuenta bancaria al proveedor"""
        pass

    @abstractmethod
    async def update_banco(
        self,
        banco_id: int,
        banco_data: Dict[str, Any]
    ) -> Optional[ProveedorBanco]:
        """Actualiza una cuenta bancaria"""
        pass

    @abstractmethod
    async def delete_banco(self, banco_id: int) -> bool:
        """Elimina una cuenta bancaria"""
        pass

    # ========================
    # Importación y exportación
    # ========================

    @abstractmethod
    async def validate_import_data(
        self,
        import_data: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Valida datos para importación masiva.
        Returns: (datos_validos, errores_por_fila)
        """
        pass

    @abstractmethod
    async def bulk_import(
        self,
        validated_data: List[Dict[str, Any]],
        created_by: Optional[int] = None
    ) -> Tuple[int, List[str]]:
        """
        Importación masiva de proveedores.
        Returns: (cantidad_importados, errores)
        """
        pass

    # ========================
    # Estadísticas y reportes
    # ========================

    @abstractmethod
    async def get_proveedores_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas generales de proveedores:
        - Total activos/inactivos
        - Total por categoría
        - Total con crédito habilitado
        - Promedios de rating, on_time_pct, defect_rate_pct
        """
        pass

    @abstractmethod
    async def get_top_proveedores_by_compras(
        self,
        limit: int = 10,
        periodo_meses: int = 12
    ) -> List[Dict[str, Any]]:
        """Obtiene los top proveedores por volumen de compras"""
        pass