#!/usr/bin/env python3
"""
Script unificado para inicializar el sistema RBAC (Roles y Permisos)

Este script ejecuta en orden:
1. Seed de permisos (68 permisos del sistema)
2. Seed de roles (5 roles principales con sus permisos)

Uso: python seed_rbac.py
"""

import asyncio
import sys
from pathlib import Path

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent))

from app.core.database import AsyncSessionLocal
from app.infrastructure.orm.models import PermissionModel, RoleModel, role_permissions
from sqlalchemy import select, insert


# ============================================================================
# DEFINICIÓN DE PERMISOS
# ============================================================================

PERMISSIONS = [
    # Administración (5 permisos)
    {
        "name": "admin.access",
        "display_name": "Acceso a Administración",
        "description": "Acceso completo al panel de administración del sistema",
        "resource": "admin",
        "action": "access",
        "category": "administracion",
    },
    {
        "name": "configuracion.read",
        "display_name": "Ver Configuración",
        "description": "Ver la configuración del sistema",
        "resource": "configuracion",
        "action": "read",
        "category": "administracion",
    },
    {
        "name": "configuracion.update",
        "display_name": "Actualizar Configuración",
        "description": "Modificar la configuración del sistema",
        "resource": "configuracion",
        "action": "update",
        "category": "administracion",
    },
    {
        "name": "sucursales.read",
        "display_name": "Ver Sucursales",
        "description": "Ver información de sucursales",
        "resource": "sucursales",
        "action": "read",
        "category": "administracion",
    },
    {
        "name": "sucursales.manage",
        "display_name": "Gestionar Sucursales",
        "description": "Crear, editar y eliminar sucursales",
        "resource": "sucursales",
        "action": "manage",
        "category": "administracion",
    },

    # Usuarios (4 permisos)
    {
        "name": "users.read",
        "display_name": "Ver Usuarios",
        "description": "Ver lista y detalles de usuarios",
        "resource": "users",
        "action": "read",
        "category": "administracion",
    },
    {
        "name": "users.create",
        "display_name": "Crear Usuarios",
        "description": "Crear nuevos usuarios en el sistema",
        "resource": "users",
        "action": "create",
        "category": "administracion",
    },
    {
        "name": "users.update",
        "display_name": "Actualizar Usuarios",
        "description": "Modificar información de usuarios existentes",
        "resource": "users",
        "action": "update",
        "category": "administracion",
    },
    {
        "name": "users.delete",
        "display_name": "Eliminar Usuarios",
        "description": "Eliminar usuarios del sistema",
        "resource": "users",
        "action": "delete",
        "category": "administracion",
    },

    # Roles (4 permisos)
    {
        "name": "roles.read",
        "display_name": "Ver Roles",
        "description": "Ver lista y detalles de roles",
        "resource": "roles",
        "action": "read",
        "category": "administracion",
    },
    {
        "name": "roles.create",
        "display_name": "Crear Roles",
        "description": "Crear nuevos roles en el sistema",
        "resource": "roles",
        "action": "create",
        "category": "administracion",
    },
    {
        "name": "roles.update",
        "display_name": "Actualizar Roles",
        "description": "Modificar roles existentes",
        "resource": "roles",
        "action": "update",
        "category": "administracion",
    },
    {
        "name": "roles.delete",
        "display_name": "Eliminar Roles",
        "description": "Eliminar roles del sistema",
        "resource": "roles",
        "action": "delete",
        "category": "administracion",
    },

    # Permisos (3 permisos)
    {
        "name": "permissions.read",
        "display_name": "Ver Permisos",
        "description": "Ver lista y detalles de permisos",
        "resource": "permissions",
        "action": "read",
        "category": "administracion",
    },
    {
        "name": "permissions.create",
        "display_name": "Crear Permisos",
        "description": "Crear nuevos permisos en el sistema",
        "resource": "permissions",
        "action": "create",
        "category": "administracion",
    },
    {
        "name": "permissions.manage",
        "display_name": "Gestionar Asignación de Permisos",
        "description": "Asignar y revocar permisos a roles",
        "resource": "permissions",
        "action": "manage",
        "category": "administracion",
    },

    # Ventas (5 permisos)
    {
        "name": "ventas.read",
        "display_name": "Ver Ventas",
        "description": "Ver lista y detalles de ventas",
        "resource": "ventas",
        "action": "read",
        "category": "ventas",
    },
    {
        "name": "ventas.create",
        "display_name": "Crear Ventas",
        "description": "Registrar nuevas ventas",
        "resource": "ventas",
        "action": "create",
        "category": "ventas",
    },
    {
        "name": "ventas.update",
        "display_name": "Actualizar Ventas",
        "description": "Modificar ventas existentes",
        "resource": "ventas",
        "action": "update",
        "category": "ventas",
    },
    {
        "name": "ventas.delete",
        "display_name": "Eliminar Ventas",
        "description": "Eliminar ventas del sistema",
        "resource": "ventas",
        "action": "delete",
        "category": "ventas",
    },
    {
        "name": "ventas.authorize",
        "display_name": "Autorizar Ventas",
        "description": "Autorizar ventas pendientes de aprobación",
        "resource": "ventas",
        "action": "authorize",
        "category": "ventas",
    },

    # Compras (5 permisos)
    {
        "name": "compras.read",
        "display_name": "Ver Compras",
        "description": "Ver lista y detalles de compras",
        "resource": "compras",
        "action": "read",
        "category": "compras",
    },
    {
        "name": "compras.create",
        "display_name": "Crear Compras",
        "description": "Registrar nuevas compras",
        "resource": "compras",
        "action": "create",
        "category": "compras",
    },
    {
        "name": "compras.update",
        "display_name": "Actualizar Compras",
        "description": "Modificar compras existentes",
        "resource": "compras",
        "action": "update",
        "category": "compras",
    },
    {
        "name": "compras.delete",
        "display_name": "Eliminar Compras",
        "description": "Eliminar compras del sistema",
        "resource": "compras",
        "action": "delete",
        "category": "compras",
    },
    {
        "name": "compras.authorize",
        "display_name": "Autorizar Compras",
        "description": "Autorizar compras pendientes de aprobación",
        "resource": "compras",
        "action": "authorize",
        "category": "compras",
    },

    # Devoluciones (7 permisos)
    {
        "name": "devoluciones.read",
        "display_name": "Ver Devoluciones",
        "description": "Ver lista y detalles de devoluciones",
        "resource": "devoluciones",
        "action": "read",
        "category": "ventas",
    },
    {
        "name": "devoluciones.create",
        "display_name": "Crear Devoluciones",
        "description": "Registrar nuevas devoluciones de productos",
        "resource": "devoluciones",
        "action": "create",
        "category": "ventas",
    },
    {
        "name": "devoluciones.update",
        "display_name": "Actualizar Devoluciones",
        "description": "Modificar devoluciones existentes",
        "resource": "devoluciones",
        "action": "update",
        "category": "ventas",
    },
    {
        "name": "devoluciones.delete",
        "display_name": "Eliminar Devoluciones",
        "description": "Eliminar devoluciones del sistema",
        "resource": "devoluciones",
        "action": "delete",
        "category": "ventas",
    },
    {
        "name": "devoluciones.validate",
        "display_name": "Validar Devoluciones",
        "description": "Validar devoluciones pendientes",
        "resource": "devoluciones",
        "action": "validate",
        "category": "ventas",
    },
    {
        "name": "devoluciones.authorize",
        "display_name": "Autorizar Devoluciones",
        "description": "Autorizar devoluciones validadas",
        "resource": "devoluciones",
        "action": "authorize",
        "category": "ventas",
    },
    {
        "name": "devoluciones.approve",
        "display_name": "Aprobar Devoluciones",
        "description": "Aprobar devoluciones autorizadas (procesa inventario y reembolso)",
        "resource": "devoluciones",
        "action": "approve",
        "category": "ventas",
    },

    # Inventario/Productos (5 permisos)
    {
        "name": "productos.read",
        "display_name": "Ver Productos",
        "description": "Ver lista y detalles de productos",
        "resource": "productos",
        "action": "read",
        "category": "inventario",
    },
    {
        "name": "productos.create",
        "display_name": "Crear Productos",
        "description": "Agregar nuevos productos al inventario",
        "resource": "productos",
        "action": "create",
        "category": "inventario",
    },
    {
        "name": "productos.update",
        "display_name": "Actualizar Productos",
        "description": "Modificar información de productos",
        "resource": "productos",
        "action": "update",
        "category": "inventario",
    },
    {
        "name": "productos.delete",
        "display_name": "Eliminar Productos",
        "description": "Eliminar productos del inventario",
        "resource": "productos",
        "action": "delete",
        "category": "inventario",
    },
    {
        "name": "inventario.manage",
        "display_name": "Gestionar Inventario",
        "description": "Gestionar stock y movimientos de inventario",
        "resource": "inventario",
        "action": "manage",
        "category": "inventario",
    },

    # Clientes (4 permisos)
    {
        "name": "clientes.read",
        "display_name": "Ver Clientes",
        "description": "Ver lista y detalles de clientes",
        "resource": "clientes",
        "action": "read",
        "category": "ventas",
    },
    {
        "name": "clientes.create",
        "display_name": "Crear Clientes",
        "description": "Registrar nuevos clientes",
        "resource": "clientes",
        "action": "create",
        "category": "ventas",
    },
    {
        "name": "clientes.update",
        "display_name": "Actualizar Clientes",
        "description": "Modificar información de clientes",
        "resource": "clientes",
        "action": "update",
        "category": "ventas",
    },
    {
        "name": "clientes.delete",
        "display_name": "Eliminar Clientes",
        "description": "Eliminar clientes del sistema",
        "resource": "clientes",
        "action": "delete",
        "category": "ventas",
    },

    # Proveedores (4 permisos)
    {
        "name": "proveedores.read",
        "display_name": "Ver Proveedores",
        "description": "Ver lista y detalles de proveedores",
        "resource": "proveedores",
        "action": "read",
        "category": "compras",
    },
    {
        "name": "proveedores.create",
        "display_name": "Crear Proveedores",
        "description": "Registrar nuevos proveedores",
        "resource": "proveedores",
        "action": "create",
        "category": "compras",
    },
    {
        "name": "proveedores.update",
        "display_name": "Actualizar Proveedores",
        "description": "Modificar información de proveedores",
        "resource": "proveedores",
        "action": "update",
        "category": "compras",
    },
    {
        "name": "proveedores.delete",
        "display_name": "Eliminar Proveedores",
        "description": "Eliminar proveedores del sistema",
        "resource": "proveedores",
        "action": "delete",
        "category": "compras",
    },

    # Reportes (4 permisos)
    {
        "name": "reportes.ventas",
        "display_name": "Reportes de Ventas",
        "description": "Acceder a reportes de ventas",
        "resource": "reportes",
        "action": "ventas",
        "category": "reportes",
    },
    {
        "name": "reportes.inventario",
        "display_name": "Reportes de Inventario",
        "description": "Acceder a reportes de inventario",
        "resource": "reportes",
        "action": "inventario",
        "category": "reportes",
    },
    {
        "name": "reportes.clientes",
        "display_name": "Reportes de Clientes",
        "description": "Acceder a reportes de clientes",
        "resource": "reportes",
        "action": "clientes",
        "category": "reportes",
    },
    {
        "name": "reportes.financieros",
        "display_name": "Reportes Financieros",
        "description": "Acceder a reportes financieros",
        "resource": "reportes",
        "action": "financieros",
        "category": "reportes",
    },

    # Cajas (4 permisos)
    {
        "name": "cajas.read",
        "display_name": "Ver Cajas",
        "description": "Ver lista y detalles de cajas registradoras",
        "resource": "cajas",
        "action": "read",
        "category": "ventas",
    },
    {
        "name": "cajas.create",
        "display_name": "Crear Cajas",
        "description": "Registrar nuevas cajas",
        "resource": "cajas",
        "action": "create",
        "category": "ventas",
    },
    {
        "name": "cajas.update",
        "display_name": "Actualizar Cajas",
        "description": "Modificar información de cajas y realizar movimientos",
        "resource": "cajas",
        "action": "update",
        "category": "ventas",
    },
    {
        "name": "cajas.delete",
        "display_name": "Eliminar Cajas",
        "description": "Eliminar cajas del sistema",
        "resource": "cajas",
        "action": "delete",
        "category": "ventas",
    },

    # Tipos de Categoría (4 permisos)
    {
        "name": "tipos.read",
        "display_name": "Ver Tipos de Categoría",
        "description": "Ver lista y detalles de tipos de categoría",
        "resource": "tipos",
        "action": "read",
        "category": "inventario",
    },
    {
        "name": "tipos.create",
        "display_name": "Crear Tipos de Categoría",
        "description": "Registrar nuevos tipos de categoría",
        "resource": "tipos",
        "action": "create",
        "category": "inventario",
    },
    {
        "name": "tipos.update",
        "display_name": "Actualizar Tipos de Categoría",
        "description": "Modificar tipos de categoría existentes",
        "resource": "tipos",
        "action": "update",
        "category": "inventario",
    },
    {
        "name": "tipos.delete",
        "display_name": "Eliminar Tipos de Categoría",
        "description": "Eliminar tipos de categoría del sistema",
        "resource": "tipos",
        "action": "delete",
        "category": "inventario",
    },

    # Clases de Categoría (4 permisos)
    {
        "name": "clases.read",
        "display_name": "Ver Clases de Categoría",
        "description": "Ver lista y detalles de clases de categoría",
        "resource": "clases",
        "action": "read",
        "category": "inventario",
    },
    {
        "name": "clases.create",
        "display_name": "Crear Clases de Categoría",
        "description": "Registrar nuevas clases de categoría",
        "resource": "clases",
        "action": "create",
        "category": "inventario",
    },
    {
        "name": "clases.update",
        "display_name": "Actualizar Clases de Categoría",
        "description": "Modificar clases de categoría existentes",
        "resource": "clases",
        "action": "update",
        "category": "inventario",
    },
    {
        "name": "clases.delete",
        "display_name": "Eliminar Clases de Categoría",
        "description": "Eliminar clases de categoría del sistema",
        "resource": "clases",
        "action": "delete",
        "category": "inventario",
    },

    # Transacciones (5 permisos)
    {
        "name": "transacciones.read",
        "display_name": "Ver Transacciones",
        "description": "Ver lista y detalles de transacciones financieras",
        "resource": "transacciones",
        "action": "read",
        "category": "finanzas",
    },
    {
        "name": "transacciones.create",
        "display_name": "Crear Transacciones",
        "description": "Registrar nuevas transacciones",
        "resource": "transacciones",
        "action": "create",
        "category": "finanzas",
    },
    {
        "name": "transacciones.update",
        "display_name": "Actualizar Transacciones",
        "description": "Modificar transacciones existentes",
        "resource": "transacciones",
        "action": "update",
        "category": "finanzas",
    },
    {
        "name": "transacciones.delete",
        "display_name": "Eliminar Transacciones",
        "description": "Anular transacciones del sistema",
        "resource": "transacciones",
        "action": "delete",
        "category": "finanzas",
    },
    {
        "name": "transacciones.confirm",
        "display_name": "Confirmar Transacciones",
        "description": "Confirmar y aprobar transacciones pendientes",
        "resource": "transacciones",
        "action": "confirm",
        "category": "finanzas",
    },

    # Pedidos (5 permisos)
    {
        "name": "pedidos.read",
        "display_name": "Ver Pedidos",
        "description": "Ver lista y detalles de pedidos de clientes",
        "resource": "pedidos",
        "action": "read",
        "category": "ventas",
    },
    {
        "name": "pedidos.create",
        "display_name": "Crear Pedidos",
        "description": "Registrar nuevos pedidos",
        "resource": "pedidos",
        "action": "create",
        "category": "ventas",
    },
    {
        "name": "pedidos.update",
        "display_name": "Actualizar Pedidos",
        "description": "Modificar pedidos existentes",
        "resource": "pedidos",
        "action": "update",
        "category": "ventas",
    },
    {
        "name": "pedidos.delete",
        "display_name": "Eliminar Pedidos",
        "description": "Cancelar pedidos del sistema",
        "resource": "pedidos",
        "action": "delete",
        "category": "ventas",
    },
    {
        "name": "pedidos.manage_status",
        "display_name": "Gestionar Estado de Pedidos",
        "description": "Cambiar estados de pedidos (preparación, envío, entrega)",
        "resource": "pedidos",
        "action": "manage_status",
        "category": "ventas",
    },

    # Notificaciones (3 permisos)
    {
        "name": "notificaciones.read",
        "display_name": "Ver Notificaciones",
        "description": "Ver notificaciones del usuario",
        "resource": "notificaciones",
        "action": "read",
        "category": "sistema",
    },
    {
        "name": "notificaciones.create",
        "display_name": "Crear Notificaciones",
        "description": "Crear notificaciones para usuarios o roles",
        "resource": "notificaciones",
        "action": "create",
        "category": "sistema",
    },
    {
        "name": "notificaciones.manage",
        "display_name": "Gestionar Notificaciones",
        "description": "Marcar como leídas y administrar notificaciones",
        "resource": "notificaciones",
        "action": "manage",
        "category": "sistema",
    },

    # Umbrales de Stock (4 permisos)
    {
        "name": "umbrales_stock.read",
        "display_name": "Ver Umbrales de Stock",
        "description": "Ver configuración de umbrales mínimos de stock",
        "resource": "umbrales_stock",
        "action": "read",
        "category": "inventario",
    },
    {
        "name": "umbrales_stock.create",
        "display_name": "Crear Umbrales de Stock",
        "description": "Configurar umbrales mínimos para productos",
        "resource": "umbrales_stock",
        "action": "create",
        "category": "inventario",
    },
    {
        "name": "umbrales_stock.update",
        "display_name": "Actualizar Umbrales de Stock",
        "description": "Modificar umbrales de stock existentes",
        "resource": "umbrales_stock",
        "action": "update",
        "category": "inventario",
    },
    {
        "name": "umbrales_stock.delete",
        "display_name": "Eliminar Umbrales de Stock",
        "description": "Eliminar configuraciones de umbrales",
        "resource": "umbrales_stock",
        "action": "delete",
        "category": "inventario",
    },

    # Stock (permisos adicionales específicos)
    {
        "name": "stock.read",
        "display_name": "Ver Stock",
        "description": "Ver niveles de stock y movimientos",
        "resource": "stock",
        "action": "read",
        "category": "inventario",
    },
    {
        "name": "stock.create",
        "display_name": "Crear Movimientos de Stock",
        "description": "Registrar entradas y salidas de stock",
        "resource": "stock",
        "action": "create",
        "category": "inventario",
    },
    {
        "name": "stock.update",
        "display_name": "Actualizar Stock",
        "description": "Ajustar cantidades de stock",
        "resource": "stock",
        "action": "update",
        "category": "inventario",
    },
    {
        "name": "stock.transfer",
        "display_name": "Transferir Stock",
        "description": "Realizar transferencias de stock entre sucursales",
        "resource": "stock",
        "action": "transfer",
        "category": "inventario",
    },
]


# ============================================================================
# DEFINICIÓN DE ROLES
# ============================================================================

ROLES_CONFIG = {
    "ADMIN": {
        "display_name": "Administrador",
        "description": "Acceso completo al sistema. Gestión de usuarios, roles, permisos y configuración.",
        "permissions": "*.*"  # Wildcard - todos los permisos
    },
    "GERENTE": {
        "display_name": "Gerente",
        "description": "Gestión operativa completa. Puede aprobar/validar operaciones pero no gestionar usuarios ni configuración.",
        "permissions": [
            # Ventas - COMPLETO
            "ventas.create", "ventas.read", "ventas.update", "ventas.delete", "ventas.authorize",
            # Compras - COMPLETO
            "compras.create", "compras.read", "compras.update", "compras.delete", "compras.authorize",
            # Devoluciones - COMPLETO
            "devoluciones.create", "devoluciones.read", "devoluciones.update", "devoluciones.delete",
            "devoluciones.validate", "devoluciones.authorize", "devoluciones.approve",
            # Productos - COMPLETO
            "productos.create", "productos.read", "productos.update", "productos.delete",
            "inventario.manage",
            # Clientes - COMPLETO
            "clientes.create", "clientes.read", "clientes.update", "clientes.delete",
            # Proveedores - COMPLETO
            "proveedores.create", "proveedores.read", "proveedores.update", "proveedores.delete",
            # Cajas - COMPLETO
            "cajas.create", "cajas.read", "cajas.update", "cajas.delete",
            # Pedidos - COMPLETO
            "pedidos.create", "pedidos.read", "pedidos.update", "pedidos.delete", "pedidos.manage_status",
            # Tipos y Clases - COMPLETO
            "tipos.create", "tipos.read", "tipos.update", "tipos.delete",
            "clases.create", "clases.read", "clases.update", "clases.delete",
            # Stock - COMPLETO
            "stock.read", "stock.create", "stock.update", "stock.transfer",
            "umbrales_stock.create", "umbrales_stock.read", "umbrales_stock.update", "umbrales_stock.delete",
            # Transacciones - COMPLETO
            "transacciones.create", "transacciones.read", "transacciones.update", "transacciones.delete", "transacciones.confirm",
            # Notificaciones - Ver y crear
            "notificaciones.read", "notificaciones.create", "notificaciones.manage",
            # Reportes - COMPLETO
            "reportes.ventas", "reportes.inventario", "reportes.clientes", "reportes.financieros",
            # Sucursales - Solo lectura
            "sucursales.read",
            # Configuración - Solo lectura
            "configuracion.read",
        ]
    },
    "VENDEDOR": {
        "display_name": "Vendedor",
        "description": "Operaciones básicas de ventas. Puede crear ventas y gestionar clientes.",
        "permissions": [
            # Ventas - Solo crear y leer
            "ventas.create", "ventas.read",
            # Productos - Solo lectura
            "productos.read",
            # Clientes - Crear y leer
            "clientes.create", "clientes.read",
            # Cajas - Lectura y actualización
            "cajas.read", "cajas.update",
            # Pedidos - Ver y actualizar estado
            "pedidos.read", "pedidos.manage_status",
            # Notificaciones - Ver propias
            "notificaciones.read",
            # Stock - Solo lectura
            "stock.read",
            # Tipos y clases - Solo lectura
            "tipos.read", "clases.read",
            # Otros - Solo lectura
            "proveedores.read",
            "sucursales.read",
        ]
    },
    "COMPRADOR": {
        "display_name": "Comprador",
        "description": "Operaciones básicas de compras. Puede crear compras y gestionar proveedores.",
        "permissions": [
            # Compras - Solo crear y leer
            "compras.create", "compras.read",
            # Productos - Solo lectura
            "productos.read",
            # Proveedores - Crear y leer
            "proveedores.create", "proveedores.read",
            # Stock - Ver y crear
            "stock.read", "stock.create",
            # Notificaciones - Ver propias
            "notificaciones.read",
            # Tipos y clases - Solo lectura
            "tipos.read", "clases.read",
            # Otros - Solo lectura
            "clientes.read",
            "sucursales.read",
        ]
    },
    "ALMACENISTA": {
        "display_name": "Almacenista",
        "description": "Gestión de inventario y productos. Control de stock y movimientos.",
        "permissions": [
            # Productos - COMPLETO
            "productos.create", "productos.read", "productos.update", "productos.delete",
            "inventario.manage",
            # Tipos y Clases - COMPLETO
            "tipos.create", "tipos.read", "tipos.update", "tipos.delete",
            "clases.create", "clases.read", "clases.update", "clases.delete",
            # Stock - COMPLETO
            "stock.read", "stock.create", "stock.update", "stock.transfer",
            "umbrales_stock.create", "umbrales_stock.read", "umbrales_stock.update", "umbrales_stock.delete",
            # Notificaciones - Ver propias
            "notificaciones.read",
            # Ver operaciones
            "compras.read",
            "ventas.read",
            "pedidos.read",
            # Otros - Solo lectura
            "proveedores.read",
            "sucursales.read",
        ]
    }
}


# ============================================================================
# FUNCIONES DE SEEDING
# ============================================================================

async def seed_permissions(session):
    """Paso 1: Poblar permisos"""
    print("=" * 70)
    print("📊 PASO 1: SEEDING DE PERMISOS")
    print("=" * 70)
    print(f"Total de permisos a insertar: {len(PERMISSIONS)}\n")

    inserted_count = 0
    updated_count = 0

    for perm_data in PERMISSIONS:
        # Verificar si el permiso ya existe
        result = await session.execute(
            select(PermissionModel).where(PermissionModel.name == perm_data["name"])
        )
        existing_perm = result.scalar_one_or_none()

        if existing_perm:
            # Actualizar permiso existente
            existing_perm.display_name = perm_data["display_name"]
            existing_perm.description = perm_data["description"]
            existing_perm.resource = perm_data["resource"]
            existing_perm.action = perm_data["action"]
            existing_perm.category = perm_data["category"]
            existing_perm.is_active = True
            updated_count += 1
        else:
            # Crear nuevo permiso
            permission = PermissionModel(
                name=perm_data["name"],
                display_name=perm_data["display_name"],
                description=perm_data["description"],
                resource=perm_data["resource"],
                action=perm_data["action"],
                category=perm_data["category"],
                is_active=True
            )
            session.add(permission)
            inserted_count += 1

    await session.commit()

    print(f"✅ Permisos creados: {inserted_count}")
    print(f"🔄 Permisos actualizados: {updated_count}")
    print(f"📊 Total: {inserted_count + updated_count}\n")


async def seed_roles(session):
    """Paso 2: Poblar roles con sus permisos"""
    print("=" * 70)
    print("🎭 PASO 2: SEEDING DE ROLES")
    print("=" * 70)
    print()

    # Obtener todos los permisos disponibles
    result = await session.execute(select(PermissionModel))
    all_permissions = {perm.name: perm.id for perm in result.scalars().all()}

    print(f"✓ Se encontraron {len(all_permissions)} permisos en la base de datos\n")

    for role_name, role_config in ROLES_CONFIG.items():
        print(f"📋 Procesando rol: {role_name}")
        print(f"   Nombre: {role_config['display_name']}")
        print(f"   Descripción: {role_config['description']}")

        # Verificar si el rol ya existe
        result = await session.execute(
            select(RoleModel).where(RoleModel.name == role_name)
        )
        existing_role = result.scalar_one_or_none()

        if existing_role:
            role = existing_role
            # Actualizar información del rol
            role.display_name = role_config["display_name"]
            role.description = role_config["description"]
            print(f"   🔄 Rol actualizado (ID: {role.id})")
        else:
            # Crear el rol
            role = RoleModel(
                name=role_name,
                display_name=role_config["display_name"],
                description=role_config["description"],
                is_active=True,
                is_system=True
            )
            session.add(role)
            await session.flush()
            print(f"   ✅ Rol creado (ID: {role.id})")

        # Obtener permisos ya asignados
        result = await session.execute(
            select(role_permissions.c.permission_id).where(
                role_permissions.c.role_id == role.id
            )
        )
        existing_permission_ids = {row[0] for row in result.fetchall()}

        # Determinar qué permisos asignar
        permissions_to_assign = []

        if role_config["permissions"] == "*.*":
            # ADMIN - Todos los permisos
            permissions_to_assign = list(all_permissions.values())
            print(f"   → Asignando TODOS los permisos (wildcard)")
        else:
            # Otros roles - Permisos específicos
            for perm_name in role_config["permissions"]:
                if perm_name in all_permissions:
                    permissions_to_assign.append(all_permissions[perm_name])
                else:
                    print(f"   ⚠️  Permiso no encontrado: {perm_name}")

        # Asignar permisos faltantes
        new_assignments = 0
        for perm_id in permissions_to_assign:
            if perm_id not in existing_permission_ids:
                await session.execute(
                    insert(role_permissions).values(
                        role_id=role.id,
                        permission_id=perm_id
                    )
                )
                new_assignments += 1

        total_permissions = len(existing_permission_ids) + new_assignments

        if new_assignments > 0:
            print(f"   ✅ Se asignaron {new_assignments} permisos nuevos")

        print(f"   📊 Total de permisos: {total_permissions}")
        print()

    await session.commit()


# ============================================================================
# FUNCIÓN PRINCIPAL
# ============================================================================

async def main():
    """Función principal que ejecuta todos los seeders"""
    print("\n")
    print("=" * 70)
    print("🌱 SEEDER RBAC - Sistema de Roles y Permisos CompraFácil")
    print("=" * 70)
    print()

    async with AsyncSessionLocal() as session:
        try:
            # Paso 1: Seed de permisos
            await seed_permissions(session)

            # Paso 2: Seed de roles
            await seed_roles(session)

            print("=" * 70)
            print("✅ PROCESO COMPLETADO EXITOSAMENTE")
            print("=" * 70)
            print()
            print("📋 Resumen:")
            print(f"   • {len(PERMISSIONS)} permisos en el sistema")
            print(f"   • {len(ROLES_CONFIG)} roles configurados")
            print()
            print("🎉 El sistema RBAC ha sido inicializado correctamente")
            print()

        except Exception as e:
            await session.rollback()
            print(f"❌ Error fatal: {e}")
            sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
