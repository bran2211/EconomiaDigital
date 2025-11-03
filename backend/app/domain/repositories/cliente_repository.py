from abc import abstractmethod
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import date

from app.domain.entities.cliente import Cliente
from app.domain.repositories.base import BaseRepository


class ClienteRepository(BaseRepository[Cliente]):
    """
    Interface del repositorio para Cliente.
    
    Define las operaciones específicas para la gestión de clientes,
    incluyendo búsquedas por campos únicos, filtros, soft delete,
    activación/desactivación y validaciones de unicidad.
    """

    # ========================
    # Operaciones básicas heredadas de BaseRepository
    # ========================
    # get_by_id, create, update, delete (soft), get_all ya están definidas
    
    # ========================
    # Búsquedas por campos únicos
    # ========================
    
    @abstractmethod
    async def get_by_id_include_deleted(self, cliente_id: int) -> Optional[Cliente]:
        """Busca un cliente por ID incluyendo los eliminados (para restore)"""
        pass
    
    @abstractmethod
    async def get_by_codigo(self, codigo: str) -> Optional[Cliente]:
        """Busca un cliente por su código único"""
        pass

    @abstractmethod
    async def get_by_email(self, email: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por email. exclude_id para validaciones de actualización"""
        pass

    @abstractmethod
    async def get_by_telefono(self, telefono: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por teléfono. exclude_id para validaciones de actualización"""
        pass

    @abstractmethod
    async def get_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por NIT. exclude_id para validaciones de actualización"""
        pass

    @abstractmethod
    async def get_by_dpi(self, dpi: str, exclude_id: Optional[int] = None) -> Optional[Cliente]:
        """Busca un cliente por DPI. exclude_id para validaciones de actualización"""
        pass

    # ========================
    # Validaciones de existencia y unicidad
    # ========================
    
    @abstractmethod
    async def exists_by_codigo(self, codigo: str) -> bool:
        """Verifica si existe un cliente con el código dado"""
        pass

    @abstractmethod
    async def exists_by_email(self, email: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el email dado"""
        pass

    @abstractmethod
    async def exists_by_telefono(self, telefono: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el teléfono dado"""
        pass

    @abstractmethod
    async def exists_by_nit(self, nit: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el NIT dado"""
        pass

    @abstractmethod
    async def exists_by_dpi(self, dpi: str, exclude_id: Optional[int] = None) -> bool:
        """Verifica si existe un cliente con el DPI dado"""
        pass

    # ========================
    # Generación de código único
    # ========================
    
    @abstractmethod
    async def generate_codigo(self) -> str:
        """
        Genera un código único para el cliente en formato CLI-YYYYMM-####
        Ejemplo: CLI-202501-0001
        """
        pass

    # ========================
    # Consultas paginadas con filtros
    # ========================
    
    @abstractmethod
    async def get_paginated(
        self,
        page: int = 1,
        limit: int = 20,
        search: Optional[str] = None,
        is_status: Optional[bool] = None,
        tiene_credito: Optional[bool] = None,
        lista_negra: Optional[bool] = None,
        sucursal_id: Optional[int] = None,
        score_min: Optional[int] = None,
        score_max: Optional[int] = None,
        plazo_max_meses: Optional[int] = None,
        created_from: Optional[date] = None,
        created_to: Optional[date] = None,
        sort_by: str = "nombre_completo",
        order: str = "asc",
        include_deleted: bool = False
    ) -> Dict[str, Any]:
        """
        Obtiene clientes paginados con filtros opcionales.
        
        Args:
            page: Número de página (1-based)
            limit: Elementos por página
            search: Búsqueda en nombre_completo, nombres, apellidos, email, telefono, nit, dpi, codigo
            is_status: Filtrar por estado activo/inactivo
            tiene_credito: Filtrar por clientes con/sin crédito
            lista_negra: Filtrar por clientes en/fuera de lista negra
            sucursal_id: Filtrar por sucursal
            score_min: Score de riesgo mínimo
            score_max: Score de riesgo máximo
            plazo_max_meses: Filtrar por plazo máximo específico
            created_from: Fecha de creación desde
            created_to: Fecha de creación hasta
            sort_by: Campo de ordenamiento (whitelist)
            order: Dirección del ordenamiento (asc/desc)
            include_deleted: Incluir registros eliminados (soft delete)
            
        Returns:
            Dict con: items, total, page, limit, pages, has_next, has_prev
        """
        pass

    # ========================
    # Operaciones de estado (soft delete y activación)
    # ========================
    
    @abstractmethod
    async def soft_delete(self, cliente_id: int, deleted_by: Optional[int] = None) -> bool:
        """
        Marca un cliente como eliminado (soft delete).
        
        Args:
            cliente_id: ID del cliente a eliminar
            deleted_by: ID del usuario que realiza la eliminación
            
        Returns:
            True si se eliminó exitosamente, False si no se encontró
        """
        pass

    @abstractmethod
    async def restore(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """
        Restaura un cliente eliminado (soft delete).
        
        Args:
            cliente_id: ID del cliente a restaurar
            updated_by: ID del usuario que realiza la restauración
            
        Returns:
            True si se restauró exitosamente, False si no se encontró
        """
        pass

    @abstractmethod
    async def activate(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """
        Activa un cliente (is_status = True).
        
        Args:
            cliente_id: ID del cliente a activar
            updated_by: ID del usuario que realiza la activación
            
        Returns:
            True si se activó exitosamente, False si no se encontró
        """
        pass

    @abstractmethod
    async def deactivate(self, cliente_id: int, updated_by: Optional[int] = None) -> bool:
        """
        Desactiva un cliente (is_status = False) y su crédito si lo tiene.
        
        Args:
            cliente_id: ID del cliente a desactivar
            updated_by: ID del usuario que realiza la desactivación
            
        Returns:
            True si se desactivó exitosamente, False si no se encontró
        """
        pass

    # ========================
    # Consultas específicas de negocio
    # ========================
    
    @abstractmethod
    async def get_clientes_con_credito(
        self,
        sucursal_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes que tienen crédito activo"""
        pass

    @abstractmethod
    async def get_clientes_lista_negra(
        self,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes en lista negra"""
        pass

    @abstractmethod
    async def get_clientes_sin_actividad(
        self,
        dias: int = 90,
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Obtiene clientes sin actividad en los últimos N días"""
        pass

    @abstractmethod
    async def get_estadisticas_credito(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas generales de crédito.
        
        Returns:
            Dict con: total_con_credito, limite_total, promedio_score, etc.
        """
        pass

    # ========================
    # Validaciones de integridad referencial
    # ========================
    
    @abstractmethod
    async def validate_sucursal_exists_and_active(self, sucursal_id: int) -> bool:
        """Valida que la sucursal exista y esté activa"""
        pass

    # ========================
    # Métodos para autenticación
    # ========================

    @abstractmethod
    async def get_by_verification_token(self, token: str) -> Optional[Cliente]:
        """Busca un cliente por token de verificación de email"""
        pass

    @abstractmethod
    async def get_by_reset_token(self, token: str) -> Optional[Cliente]:
        """Busca un cliente por token de reset de contraseña"""
        pass

    # ========================
    # Métodos para reportes
    # ========================

    @abstractmethod
    async def get_clientes_para_reporte(
        self,
        fecha_desde: Optional[date] = None,
        fecha_hasta: Optional[date] = None,
        estado: Optional[bool] = None,
        busqueda: Optional[str] = None
    ) -> List[Cliente]:
        """
        Obtiene clientes para reporte con filtros.

        Args:
            fecha_desde: Fecha de registro desde
            fecha_hasta: Fecha de registro hasta
            estado: Estado del cliente (activo/inactivo)
            busqueda: Búsqueda por nombre o email

        Returns:
            Lista de clientes que cumplen los filtros
        """
        pass