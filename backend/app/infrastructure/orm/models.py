from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import List

from sqlalchemy import Boolean, DateTime, Integer, BigInteger, String, Text, func, Enum as SQLEnum, ForeignKey, Table, Column, Numeric, CheckConstraint, Date, JSON
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


class RoleModel(Base):
    """Modelo ORM para roles del sistema"""
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True,
        comment="Nombre técnico del rol (admin, manager, sales)"
    )
    display_name: Mapped[str] = mapped_column(
        String(100), nullable=False,
        comment="Nombre legible para mostrar"
    )
    description: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="Descripción del rol y sus permisos"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, index=True
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        comment="Si es un rol del sistema (no se puede eliminar)"
    )
    permissions: Mapped[dict] = mapped_column(
        JSON, nullable=True,
        comment="Permisos específicos del rol en formato JSON"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )


class PermissionModel(Base):
    """Modelo ORM para permisos del sistema"""
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True,
        comment="Nombre técnico del permiso (resource.action)"
    )
    display_name: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Nombre legible para mostrar"
    )
    description: Mapped[str] = mapped_column(
        Text, nullable=False,
        comment="Descripción del permiso"
    )
    resource: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="Recurso al que aplica (users, products, sales, etc.)"
    )
    action: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="Acción permitida (create, read, update, delete, etc.)"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(
        String(50), nullable=True, index=True,
        comment="Categoría para agrupar (administracion, ventas, inventario)"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )


# Tabla de asociación many-to-many para roles y permisos
role_permissions = Table(
    'role_permissions',
    Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('role_id', Integer, ForeignKey('roles.id', ondelete='CASCADE'), nullable=False, index=True),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE'), nullable=False, index=True),
    Column('created_at', DateTime, default=func.now(), nullable=False)
)


# Tabla de asociación many-to-many para users y branches
user_branches = Table(
    'user_branches',
    Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('user_id', Integer, ForeignKey('users.id'), nullable=False),
    Column('branch_id', Integer, ForeignKey('branches.id'), nullable=False),
    Column('created_at', DateTime, default=func.now(), nullable=False)
)


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, values_callable=lambda x: [e.value for e in x]),
        default=UserRole.SALES,
        nullable=False
    )
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id"), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Relación many-to-many con branches
    branches = relationship("BranchModel", secondary=user_branches, back_populates="users")


class BranchModel(Base):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_main: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Relación many-to-many con users
    users = relationship("UserModel", secondary=user_branches, back_populates="branches")
    
    # Relación one-to-many con clientes
    clientes = relationship("ClienteModel", back_populates="sucursal")
    
    # Relación many-to-many con proveedores (se define después de crear la tabla)
    # proveedores = relationship("ProveedorModel", secondary=proveedor_sucursales, back_populates="sucursales")


class TipoCategoriaModel(Base):
    __tablename__ = "tipos_categoria"

    id_tipo: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=True)
    orden: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    meta_title: Mapped[str] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)

    # Relación one-to-many con clases
    clases = relationship("ClaseCategoriaModel", back_populates="tipo", cascade="all, delete-orphan")

    # Crear índice único compuesto para nombre (case insensitive)
    __table_args__ = (
        sa.Index('ix_tipo_nombre_unique', sa.func.lower(nombre), unique=True),
    )


class ClaseCategoriaModel(Base):
    __tablename__ = "clases_categoria"

    id_clase: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tipo_id: Mapped[int] = mapped_column(Integer, ForeignKey("tipos_categoria.id_tipo"), nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(150), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=True)
    orden: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    meta_title: Mapped[str] = mapped_column(String(200), nullable=True)
    meta_description: Mapped[str] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)

    # Relación many-to-one con tipo
    tipo = relationship("TipoCategoriaModel", back_populates="clases")

    # Índices únicos compuestos
    __table_args__ = (
        sa.UniqueConstraint('tipo_id', 'slug', name='uq_clase_tipo_slug'),
        sa.Index('ix_clase_tipo_nombre_unique', 'tipo_id', sa.func.lower(nombre), unique=True),
    )


class ProductoModel(Base):
    """
    Modelo ORM para productos del catálogo.
    
    Mapea campos del Excel original:
    - CODIGO → codigo (único)
    - PRODUCTO → nombre  
    - UNITARIO → precio_unitario (Decimal normalizado)
    - SALDO → saldo (stock)
    - ID TIPO → tipo_id (FK)
    - ID CLASE → clase_id (FK)
    
    Usa is_status (BOOLEAN) como único indicador de estado estándar.
    """
    __tablename__ = "productos"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    marca: Mapped[str] = mapped_column(String(100), index=True, nullable=True)
    modelo: Mapped[str] = mapped_column(String(100), index=True, nullable=True)
    
    # Campos numéricos con validaciones
    precio_unitario: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), 
        CheckConstraint('precio_unitario > 0', name='check_precio_positivo'),
        nullable=False
    )
    saldo: Mapped[int] = mapped_column(
        Integer, 
        CheckConstraint('saldo >= 0', name='check_saldo_no_negativo'),
        default=0, 
        nullable=False
    )
    
    # Campo de estado estándar
    is_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    # Campos de ofertas
    en_oferta: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    precio_oferta: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        CheckConstraint('precio_oferta >= 0', name='check_precio_oferta_no_negativo'),
        nullable=True
    )
    descuento_porcentaje: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('descuento_porcentaje >= 0 AND descuento_porcentaje <= 100', name='check_descuento_valido'),
        nullable=True
    )
    fecha_inicio_oferta: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    fecha_fin_oferta: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    
    # Referencias de catálogo (FK a tablas existentes)
    tipo_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("tipos_categoria.id_tipo"), 
        index=True, 
        nullable=False
    )
    clase_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("clases_categoria.id_clase"), 
        index=True, 
        nullable=False
    )
    
    # Campo generado automáticamente
    slug: Mapped[str] = mapped_column(String(200), nullable=True)
    
    # Metadatos de auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    created_by: Mapped[int] = mapped_column(Integer, nullable=True)
    updated_by: Mapped[int] = mapped_column(Integer, nullable=True)
    deleted_by: Mapped[int] = mapped_column(Integer, nullable=True)
    
    # Relaciones
    imagenes = relationship("ProductoImagenModel", back_populates="producto", cascade="all, delete-orphan")
    tipo = relationship("TipoCategoriaModel", foreign_keys=[tipo_id])
    clase = relationship("ClaseCategoriaModel", foreign_keys=[clase_id])
    
    # Índices y constraints
    __table_args__ = (
        # Índices para optimizar búsquedas frecuentes
        sa.Index('ix_producto_codigo', 'codigo'),
        sa.Index('ix_producto_nombre', 'nombre'),
        sa.Index('ix_producto_marca', 'marca'),
        sa.Index('ix_producto_modelo', 'modelo'),
        sa.Index('ix_producto_status', 'is_status'),
        sa.Index('ix_producto_tipo_clase', 'tipo_id', 'clase_id'),
        sa.Index('ix_producto_precio', 'precio_unitario'),
        sa.Index('ix_producto_saldo', 'saldo'),

        # Índices para ofertas
        sa.Index('ix_producto_en_oferta', 'en_oferta'),
        sa.Index('ix_producto_precio_oferta', 'precio_oferta'),
        sa.Index('ix_producto_fechas_oferta', 'fecha_inicio_oferta', 'fecha_fin_oferta'),

        # Índice para búsquedas full-text (nombre + marca + modelo)
        sa.Index('ix_producto_search', 'nombre', 'marca', 'modelo'),
    )


class ProductoImagenModel(Base):
    """
    Modelo ORM para imágenes de productos.
    
    Gestiona múltiples imágenes por producto con:
    - URL de la imagen (almacenada en S3)
    - Orden de visualización
    - Indicador de imagen principal (única por producto)
    """
    __tablename__ = "producto_imagenes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("productos.id"), 
        index=True, 
        nullable=False
    )
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    es_principal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    
    # Relación inversa
    producto = relationship("ProductoModel", back_populates="imagenes")
    
    # Constraints para garantizar integridad
    __table_args__ = (
        # Índice para consultas frecuentes por producto
        sa.Index('ix_imagen_producto', 'producto_id'),
        sa.Index('ix_imagen_orden', 'producto_id', 'orden'),
        
        # Constraint para garantizar orden positivo
        CheckConstraint('orden > 0', name='check_orden_positivo'),
        
        # Nota: La constraint de "única principal por producto" 
        # se maneja en la lógica de negocio debido a que SQLite
        # no soporta partial unique indexes de manera estándar
    )


class ProductoStockModel(Base):
    """
    Modelo ORM para stock de productos por sucursal.
    
    Permite manejar inventario independiente en cada ubicación,
    con límites mínimos y máximos configurables.
    """
    __tablename__ = "producto_stock"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("productos.id"), 
        index=True, 
        nullable=False
    )
    branch_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("branches.id"), 
        index=True, 
        nullable=False
    )
    cantidad: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad >= 0', name='check_cantidad_no_negativa'),
        default=0,
        nullable=False
    )
    stock_minimo: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('stock_minimo >= 0', name='check_stock_minimo_no_negativo'),
        nullable=True
    )
    stock_maximo: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('stock_maximo >= 0', name='check_stock_maximo_no_negativo'),
        nullable=True
    )
    
    # Metadatos de auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(Integer, nullable=True)
    updated_by: Mapped[int] = mapped_column(Integer, nullable=True)
    
    # Relaciones
    producto = relationship("ProductoModel", foreign_keys=[producto_id])
    branch = relationship("BranchModel", foreign_keys=[branch_id])
    
    # Índices y constraints
    __table_args__ = (
        # Constraint único: un registro de stock por producto-sucursal
        sa.UniqueConstraint('producto_id', 'branch_id', name='uq_producto_branch_stock'),
        
        # Índices para consultas frecuentes
        sa.Index('ix_stock_producto', 'producto_id'),
        sa.Index('ix_stock_branch', 'branch_id'),
        sa.Index('ix_stock_cantidad', 'cantidad'),
        sa.Index('ix_stock_bajo', 'cantidad', 'stock_minimo'),
        
        # Constraint para validar stock_maximo >= stock_minimo
        CheckConstraint(
            'stock_maximo IS NULL OR stock_minimo IS NULL OR stock_maximo >= stock_minimo',
            name='check_stock_maximo_mayor_minimo'
        ),
    )


class MovimientoStockModel(Base):
    """
    Modelo ORM para movimientos de stock.
    
    Registra todas las entradas, salidas y transferencias de inventario
    para mantener trazabilidad completa.
    """
    __tablename__ = "movimientos_stock"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("productos.id"), 
        index=True, 
        nullable=False
    )
    branch_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("branches.id"), 
        index=True, 
        nullable=False
    )
    tipo_movimiento: Mapped[str] = mapped_column(
        SQLEnum('ENTRADA', 'SALIDA', 'TRANSFERENCIA_OUT', 'TRANSFERENCIA_IN', 'AJUSTE', 'DEVOLUCION', name='tipo_movimiento_enum'),
        nullable=False,
        index=True
    )
    cantidad: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad > 0', name='check_cantidad_positiva'),
        nullable=False
    )
    cantidad_anterior: Mapped[int] = mapped_column(Integer, nullable=False)
    cantidad_nueva: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad_nueva >= 0', name='check_cantidad_nueva_no_negativa'),
        nullable=False
    )
    
    # Campos opcionales
    motivo: Mapped[str] = mapped_column(String(200), nullable=True)
    referencia: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    branch_destino_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=True,
        index=True
    )
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Metadatos de auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    created_by: Mapped[int] = mapped_column(Integer, nullable=True)
    
    # Relaciones
    producto = relationship("ProductoModel", foreign_keys=[producto_id])
    branch = relationship("BranchModel", foreign_keys=[branch_id])
    branch_destino = relationship("BranchModel", foreign_keys=[branch_destino_id])
    
    # Índices para consultas frecuentes
    __table_args__ = (
        sa.Index('ix_movimiento_producto_fecha', 'producto_id', 'created_at'),
        sa.Index('ix_movimiento_branch_fecha', 'branch_id', 'created_at'),
        sa.Index('ix_movimiento_tipo_fecha', 'tipo_movimiento', 'created_at'),
        sa.Index('ix_movimiento_referencia', 'referencia'),
    )


class ExampleModel(Base):
    __tablename__ = "examples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)


class GeneroEnum(str, Enum):
    MASCULINO = "masculino"
    FEMENINO = "femenino"
    OTRO = "otro"
    NO_ESPECIFICA = "no_especifica"


class ClienteModel(Base):
    """
    Modelo ORM para Cliente.
    
    Incluye validaciones de negocio específicas para Guatemala:
    - Formatos de teléfono guatemalteco
    - NIT (incluyendo CF)
    - DPI de 13 dígitos
    - Reglas de crédito y lista negra
    """
    __tablename__ = "clientes"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    nombres: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    nombre_completo: Mapped[str] = mapped_column(String(210), nullable=False, index=True)
    
    # Contacto
    email: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=True)
    telefono: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    
    # Documentos de identidad
    nit: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=True)
    dpi: Mapped[str] = mapped_column(String(13), unique=True, index=True, nullable=True)
    
    # Información personal
    fecha_nacimiento: Mapped[date] = mapped_column(Date, nullable=True)
    genero: Mapped[GeneroEnum] = mapped_column(
        SQLEnum(GeneroEnum), nullable=True
    )
    
    # Campos de crédito
    tiene_credito: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    limite_credito: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('limite_credito >= 0', name='check_limite_credito_positivo'),
        default=Decimal('0.00'),
        nullable=False
    )
    plazo_max_meses: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('plazo_max_meses >= 0 AND plazo_max_meses <= 18', name='check_plazo_valido'),
        default=0,
        nullable=False
    )
    score_riesgo: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('score_riesgo >= 0 AND score_riesgo <= 100', name='check_score_riesgo_valido'),
        default=50,
        nullable=False,
        index=True
    )
    lista_negra: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    
    # Referencias
    sucursal_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=True,
        index=True
    )

    # Campos de autenticación
    password_hash: Mapped[str] = mapped_column(String(255), nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_verification_token: Mapped[str] = mapped_column(String(255), nullable=True)
    password_reset_token: Mapped[str] = mapped_column(String(255), nullable=True)
    password_reset_expires: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_login: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Estado y auditoría
    is_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    
    # Auditoría de usuarios
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    sucursal = relationship("BranchModel", back_populates="clientes")
    pedidos = relationship("PedidoModel", back_populates="cliente", cascade="all, delete-orphan")

    # Relaciones de auditoría
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])
    deleter = relationship("UserModel", foreign_keys=[deleted_by])

    # Índices compuestos y configuraciones adicionales
    __table_args__ = (
        # Índices compuestos para búsquedas eficientes
        sa.Index('ix_cliente_nombres_apellidos', nombres, apellidos),
        sa.Index('ix_cliente_status_credito', is_status, tiene_credito),
        sa.Index('ix_cliente_sucursal_status', sucursal_id, is_status),
        sa.Index('ix_cliente_created_status', created_at, is_status),
        sa.Index('ix_cliente_score_credito', score_riesgo, tiene_credito),
        
        # Índice para búsqueda de texto
        sa.Index('ix_cliente_search', nombre_completo, nombres, apellidos),
        
        # Constraints adicionales
        CheckConstraint(
            "(tiene_credito = false AND limite_credito = 0 AND plazo_max_meses = 0) OR "
            "(tiene_credito = true AND limite_credito > 0 AND plazo_max_meses >= 3)",
            name='check_credito_consistency'
        ),
        CheckConstraint(
            "(lista_negra = false) OR (lista_negra = true AND tiene_credito = false)",
            name='check_lista_negra_no_credito'
        ),
        CheckConstraint(
            "(is_status = true) OR (is_status = false AND tiene_credito = false)",
            name='check_inactivo_no_credito'
        ),
    )


# ========================
# PROVEEDOR MODELS
# ========================

class TipoPersonaEnum(str, Enum):
    INDIVIDUAL = "individual"
    JURIDICA = "juridica"
    CONSUMIDOR_FINAL_EXCEPCIONAL = "consumidor_final_excepcional"


class CategoriaProveedorEnum(str, Enum):
    FABRICANTE = "fabricante"
    DISTRIBUIDOR = "distribuidor"
    MAYORISTA = "mayorista"
    SERVICIOS = "servicios"
    LOGISTICA = "logistica"
    OTRO = "otro"


class TerminoPagoEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA_ANTICIPADA = "transferencia_anticipada"


class MetodoPagoPreferidoEnum(str, Enum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    TARJETA = "tarjeta"
    CHEQUE = "cheque"


# Tabla de asociación many-to-many para proveedores y sucursales
proveedor_sucursales = Table(
    'proveedor_sucursales',
    Base.metadata,
    Column('id', Integer, primary_key=True),
    Column('proveedor_id', Integer, ForeignKey('proveedores.id'), nullable=False),
    Column('branch_id', Integer, ForeignKey('branches.id'), nullable=False),
    Column('condiciones_especiales', Text, nullable=True),
    Column('dias_visita', JSON, nullable=True),
    Column('created_at', DateTime, default=func.now(), nullable=False),
    Column('updated_at', DateTime, default=func.now(), onupdate=func.now(), nullable=True)
)


class ProveedorModel(Base):
    """
    Modelo ORM para Proveedor.
    
    Representa a los proveedores del sistema con validaciones específicas
    para Guatemala y reglas de negocio para crédito y bloqueo.
    """
    __tablename__ = "proveedores"

    # Identificación y datos básicos
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    nombre_legal: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    nombre_comercial: Mapped[str] = mapped_column(String(200), nullable=True, index=True)
    nit: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    tipo_persona: Mapped[TipoPersonaEnum] = mapped_column(
        SQLEnum(TipoPersonaEnum), 
        default=TipoPersonaEnum.JURIDICA,
        nullable=False,
        index=True
    )
    
    # Contacto
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    telefono: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    website: Mapped[str] = mapped_column(String(300), nullable=True)
    
    # Clasificación
    categoria: Mapped[CategoriaProveedorEnum] = mapped_column(
        SQLEnum(CategoriaProveedorEnum),
        nullable=False,
        index=True
    )
    
    # Ubicación
    pais: Mapped[str] = mapped_column(String(100), default="Guatemala", nullable=False)
    departamento: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    municipio: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    direccion: Mapped[str] = mapped_column(String(400), nullable=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Estado
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    bloqueado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    
    # Crédito
    credito_habilitado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    dias_credito: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('dias_credito >= 0 AND dias_credito <= 120', name='check_dias_credito_rango'),
        nullable=True
    )
    limite_credito: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('limite_credito >= 0', name='check_limite_credito_positivo'),
        nullable=True
    )
    saldo_actual: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        CheckConstraint('saldo_actual >= 0', name='check_saldo_actual_positivo'),
        default=Decimal('0.00'),
        nullable=False
    )
    
    # Pagos
    termino_pago: Mapped[TerminoPagoEnum] = mapped_column(
        SQLEnum(TerminoPagoEnum),
        default=TerminoPagoEnum.CONTADO,
        nullable=False,
        index=True
    )
    metodo_pago_preferido: Mapped[MetodoPagoPreferidoEnum] = mapped_column(
        SQLEnum(MetodoPagoPreferidoEnum),
        nullable=True
    )
    
    # Calidad y cumplimiento
    rating: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_rango'),
        default=5,
        nullable=False,
        index=True
    )
    on_time_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        CheckConstraint('on_time_pct >= 0 AND on_time_pct <= 100', name='check_on_time_pct_rango'),
        default=Decimal('100.0'),
        nullable=False
    )
    defect_rate_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        CheckConstraint('defect_rate_pct >= 0 AND defect_rate_pct <= 100', name='check_defect_rate_pct_rango'),
        default=Decimal('0.0'),
        nullable=False
    )
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    
    # Auditoría de usuarios
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    contactos = relationship("ProveedorContactoModel", back_populates="proveedor", cascade="all, delete-orphan")
    direcciones = relationship("ProveedorDireccionModel", back_populates="proveedor", cascade="all, delete-orphan")
    bancos = relationship("ProveedorBancoModel", back_populates="proveedor", cascade="all, delete-orphan")
    
    # Relación many-to-many con sucursales
    sucursales = relationship("BranchModel", secondary=proveedor_sucursales)
    
    # Relaciones de auditoría
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])
    deleter = relationship("UserModel", foreign_keys=[deleted_by])

    # Índices y constraints
    __table_args__ = (
        # Índices para búsqueda
        sa.Index('ix_proveedor_search', nombre_legal, nombre_comercial),
        sa.Index('ix_proveedor_nit_codigo', nit, codigo),
        sa.Index('ix_proveedor_categoria_estado', categoria, activo, bloqueado),
        sa.Index('ix_proveedor_credito', credito_habilitado, termino_pago),
        sa.Index('ix_proveedor_ubicacion', pais, departamento, municipio),
        sa.Index('ix_proveedor_rating_performance', rating, on_time_pct),
        sa.Index('ix_proveedor_created_status', created_at, activo),
        
        # Constraints de negocio
        CheckConstraint(
            "(credito_habilitado = false) OR "
            "(credito_habilitado = true AND dias_credito IS NOT NULL AND limite_credito IS NOT NULL AND limite_credito > 0 AND termino_pago = 'credito')",
            name='check_proveedor_credito_consistency'
        ),
        CheckConstraint(
            "(tipo_persona != 'consumidor_final_excepcional') OR "
            "(tipo_persona = 'consumidor_final_excepcional' AND credito_habilitado = false AND termino_pago = 'contado')",
            name='check_proveedor_consumidor_final_no_credito'
        ),
    )


class ProveedorContactoModel(Base):
    """Modelo ORM para contactos de proveedores"""
    __tablename__ = "proveedor_contactos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proveedor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("proveedores.id"),
        nullable=False,
        index=True
    )
    nombre: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    cargo: Mapped[str] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(200), nullable=True, index=True)
    telefono: Mapped[str] = mapped_column(String(20), nullable=True)
    whatsapp: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notas: Mapped[str] = mapped_column(Text, nullable=True)
    principal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    
    # Relación
    proveedor = relationship("ProveedorModel", back_populates="contactos")
    
    # Índices y constraints
    __table_args__ = (
        # Email único por proveedor
        sa.UniqueConstraint('proveedor_id', 'email', name='uq_proveedor_contacto_email'),
        sa.Index('ix_contacto_proveedor_principal', 'proveedor_id', 'principal'),
        sa.Index('ix_contacto_nombre', 'nombre'),
    )


class ProveedorDireccionModel(Base):
    """Modelo ORM para direcciones de proveedores"""
    __tablename__ = "proveedor_direcciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proveedor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("proveedores.id"),
        nullable=False,
        index=True
    )
    etiqueta: Mapped[str] = mapped_column(String(50), nullable=False)
    pais: Mapped[str] = mapped_column(String(100), default="Guatemala", nullable=False)
    departamento: Mapped[str] = mapped_column(String(100), nullable=True)
    municipio: Mapped[str] = mapped_column(String(100), nullable=True)
    linea1: Mapped[str] = mapped_column(String(200), nullable=False)
    linea2: Mapped[str] = mapped_column(String(200), nullable=True)
    codigo_postal: Mapped[str] = mapped_column(String(10), nullable=True)
    es_facturacion: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    es_envio: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Relación
    proveedor = relationship("ProveedorModel", back_populates="direcciones")
    
    # Índices
    __table_args__ = (
        sa.Index('ix_direccion_proveedor_tipo', 'proveedor_id', 'es_facturacion', 'es_envio'),
    )


class ProveedorBancoModel(Base):
    """Modelo ORM para cuentas bancarias de proveedores"""
    __tablename__ = "proveedor_bancos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proveedor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("proveedores.id"),
        nullable=False,
        index=True
    )
    banco: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    tipo_cuenta: Mapped[str] = mapped_column(String(50), nullable=False)
    numero_cuenta: Mapped[str] = mapped_column(String(50), nullable=False)
    titular: Mapped[str] = mapped_column(String(200), nullable=False)
    moneda: Mapped[str] = mapped_column(String(3), default="GTQ", nullable=False)
    swift_aba: Mapped[str] = mapped_column(String(20), nullable=True)
    
    # Relación
    proveedor = relationship("ProveedorModel", back_populates="bancos")
    
    # Índices
    __table_args__ = (
        sa.Index('ix_banco_proveedor_moneda', 'proveedor_id', 'moneda'),
    )


# ================================================================
# MÓDULO DE CAJAS Y CUENTAS BANCARIAS
# ================================================================

class MonedaEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class EstadoCajaEnum(str, Enum):
    CERRADA = "cerrada"
    ABIERTA = "abierta"
    ARQUEO_PENDIENTE = "arqueo_pendiente"
    BLOQUEADA = "bloqueada"


class TipoCajaEnum(str, Enum):
    OPERATIVA = "operativa"  # Caja que se abre/cierra diariamente
    CUENTA_RECEPTORA = "cuenta_receptora"  # Cuenta que recibe transferencias de cierre


class TipoMovimientoCajaEnum(str, Enum):
    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


class OrigenMovimientoEnum(str, Enum):
    VENTA = "VENTA"
    COMPRA = "COMPRA"
    DEVOLUCION = "DEVOLUCION"
    AJUSTE = "AJUSTE"
    OTROS = "OTROS"


class TipoCuentaEnum(str, Enum):
    MONETARIA = "monetaria"
    AHORRO = "ahorro"
    CHEQUES = "cheques"


class TipoMovimientoCuentaEnum(str, Enum):
    DEPOSITO = "deposito"
    RETIRO = "retiro"
    TRANSFERENCIA_INTERNA = "transferencia_interna"
    CARGO = "cargo"
    ABONO = "abono"
    AJUSTE = "ajuste"


class CajaModel(Base):
    __tablename__ = "cajas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    codigo: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sucursal_id: Mapped[int] = mapped_column(Integer, ForeignKey("branches.id"), nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    moneda: Mapped[MonedaEnum] = mapped_column(
        SQLEnum(MonedaEnum), default=MonedaEnum.GTQ, nullable=False, index=True
    )
    tipo_caja: Mapped[TipoCajaEnum] = mapped_column(
        SQLEnum(TipoCajaEnum, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        default=TipoCajaEnum.OPERATIVA, nullable=False, index=True
    )
    saldo_inicial: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0, nullable=False)
    saldo_actual: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0, nullable=False, index=True)
    limite_efectivo: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=True)
    estado: Mapped[EstadoCajaEnum] = mapped_column(
        SQLEnum(EstadoCajaEnum), default=EstadoCajaEnum.CERRADA, nullable=False, index=True
    )
    correlativo_recibo: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None, index=True)
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    sucursal = relationship("BranchModel")
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    aperturas = relationship("AperturaCajaModel", back_populates="caja", cascade="all, delete-orphan")
    cierres = relationship("CierreCajaModel", back_populates="caja", cascade="all, delete-orphan")
    movimientos = relationship("MovimientoCajaModel", back_populates="caja", cascade="all, delete-orphan")
    transferencias_origen = relationship("TransferenciaCajaModel", foreign_keys="TransferenciaCajaModel.caja_origen_id", back_populates="caja_origen")
    transferencias_destino = relationship("TransferenciaCajaModel", foreign_keys="TransferenciaCajaModel.caja_destino_id", back_populates="caja_destino")

    # Relaciones de auditoría
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])
    deleter = relationship("UserModel", foreign_keys=[deleted_by])

    # Constraints y índices
    __table_args__ = (
        # Código único por sucursal
        sa.UniqueConstraint('codigo', 'sucursal_id', name='uq_caja_codigo_sucursal'),
        # Índices de búsqueda
        sa.Index('ix_caja_search', nombre, codigo),
        sa.Index('ix_caja_estado_sucursal', estado, sucursal_id, activa),
        sa.Index('ix_caja_moneda_estado', moneda, estado),
        # Constraint de negocio: saldos no negativos
        CheckConstraint('saldo_inicial >= 0', name='check_caja_saldo_inicial_positive'),
        CheckConstraint('limite_efectivo IS NULL OR limite_efectivo >= 0', name='check_caja_limite_efectivo_positive'),
        CheckConstraint('correlativo_recibo >= 1', name='check_caja_correlativo_recibo_positive'),
    )


class AperturaCajaModel(Base):
    __tablename__ = "aperturas_caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    caja_id: Mapped[int] = mapped_column(Integer, ForeignKey("cajas.id"), nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    monto_apertura: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    caja = relationship("CajaModel", back_populates="aperturas")
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Constraints
    __table_args__ = (
        CheckConstraint('monto_apertura >= 0', name='check_apertura_monto_positive'),
        sa.Index('ix_apertura_fecha_caja', fecha_hora, caja_id),
        sa.Index('ix_apertura_usuario_fecha', usuario_id, fecha_hora),
    )


class CierreCajaModel(Base):
    __tablename__ = "cierres_caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    caja_id: Mapped[int] = mapped_column(Integer, ForeignKey("cajas.id"), nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    monto_teorico: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    monto_declarado: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    diferencia: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, index=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    detalle_denom: Mapped[dict] = mapped_column(JSON, nullable=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    caja = relationship("CajaModel", back_populates="cierres")
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Constraints
    __table_args__ = (
        CheckConstraint('monto_teorico >= 0', name='check_cierre_monto_teorico_positive'),
        CheckConstraint('monto_declarado >= 0', name='check_cierre_monto_declarado_positive'),
        sa.Index('ix_cierre_fecha_caja', fecha_hora, caja_id),
        sa.Index('ix_cierre_diferencia', diferencia),
        sa.Index('ix_cierre_usuario_fecha', usuario_id, fecha_hora),
    )


class MovimientoCajaModel(Base):
    __tablename__ = "movimientos_caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    caja_id: Mapped[int] = mapped_column(Integer, ForeignKey("cajas.id"), nullable=False, index=True)
    tipo: Mapped[TipoMovimientoCajaEnum] = mapped_column(
        SQLEnum(TipoMovimientoCajaEnum), nullable=False, index=True
    )
    monto: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, index=True)
    concepto: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    origen: Mapped[OrigenMovimientoEnum] = mapped_column(
        SQLEnum(OrigenMovimientoEnum), nullable=False, index=True
    )
    referencia: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    recibo_num: Mapped[int] = mapped_column(Integer, nullable=True, index=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    caja = relationship("CajaModel", back_populates="movimientos")
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Constraints
    __table_args__ = (
        CheckConstraint('monto > 0', name='check_movimiento_monto_positive'),
        sa.Index('ix_movimiento_fecha_tipo_caja', fecha_hora, tipo, caja_id),
        sa.Index('ix_movimiento_origen_referencia', origen, referencia),
        sa.Index('ix_movimiento_usuario_fecha', usuario_id, fecha_hora),
        sa.Index('ix_movimiento_recibo', caja_id, recibo_num),
        sa.Index('ix_movimiento_concepto_search', sa.func.lower(concepto)),
    )


class TransferenciaCajaModel(Base):
    __tablename__ = "transferencias_caja"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    caja_origen_id: Mapped[int] = mapped_column(Integer, ForeignKey("cajas.id"), nullable=False, index=True)
    caja_destino_id: Mapped[int] = mapped_column(Integer, ForeignKey("cajas.id"), nullable=False, index=True)
    monto: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    inter_sucursal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    caja_origen = relationship("CajaModel", foreign_keys=[caja_origen_id], back_populates="transferencias_origen")
    caja_destino = relationship("CajaModel", foreign_keys=[caja_destino_id], back_populates="transferencias_destino")
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Constraints
    __table_args__ = (
        CheckConstraint('monto > 0', name='check_transferencia_monto_positive'),
        CheckConstraint('caja_origen_id != caja_destino_id', name='check_transferencia_cajas_different'),
        sa.Index('ix_transferencia_fecha_cajas', fecha_hora, caja_origen_id, caja_destino_id),
        sa.Index('ix_transferencia_inter_sucursal', inter_sucursal, fecha_hora),
        sa.Index('ix_transferencia_usuario_fecha', usuario_id, fecha_hora),
    )


class CuentaBancariaModel(Base):
    __tablename__ = "cuentas_bancarias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    banco: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    numero_cuenta: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    tipo: Mapped[TipoCuentaEnum] = mapped_column(
        SQLEnum(TipoCuentaEnum), nullable=False, index=True
    )
    titular: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    moneda: Mapped[MonedaEnum] = mapped_column(
        SQLEnum(MonedaEnum), default=MonedaEnum.GTQ, nullable=False, index=True
    )
    sucursal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id"), nullable=True, index=True
    )  # Null for corporate accounts
    saldo_actual: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, nullable=False, index=True)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None, index=True)
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    sucursal = relationship("BranchModel")
    movimientos = relationship(
        "MovimientoCuentaModel", 
        foreign_keys="MovimientoCuentaModel.cuenta_id",
        back_populates="cuenta", 
        cascade="all, delete-orphan"
    )
    
    # Relaciones de auditoría
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])
    deleter = relationship("UserModel", foreign_keys=[deleted_by])

    # Constraints y índices
    __table_args__ = (
        # Número de cuenta único por banco
        sa.UniqueConstraint('banco', 'numero_cuenta', name='uq_cuenta_banco_numero'),
        # Índices de búsqueda
        sa.Index('ix_cuenta_search', banco, numero_cuenta, titular),
        sa.Index('ix_cuenta_tipo_moneda', tipo, moneda),
        sa.Index('ix_cuenta_sucursal_activa', sucursal_id, activa),
        sa.Index('ix_cuenta_banco_titular', banco, titular),
    )


class MovimientoCuentaModel(Base):
    __tablename__ = "movimientos_cuenta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cuenta_id: Mapped[int] = mapped_column(Integer, ForeignKey("cuentas_bancarias.id"), nullable=False, index=True)
    tipo: Mapped[TipoMovimientoCuentaEnum] = mapped_column(
        SQLEnum(TipoMovimientoCuentaEnum), nullable=False, index=True
    )
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, index=True)
    descripcion: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    fecha_valor: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    referencia: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    cuenta_destino_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cuentas_bancarias.id"), nullable=True, index=True
    )  # For internal transfers
    
    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    cuenta = relationship(
        "CuentaBancariaModel", 
        foreign_keys=[cuenta_id], 
        back_populates="movimientos"
    )
    cuenta_destino = relationship(
        "CuentaBancariaModel", 
        foreign_keys=[cuenta_destino_id]
    )
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Constraints
    __table_args__ = (
        CheckConstraint('monto > 0', name='check_movimiento_cuenta_monto_positive'),
        CheckConstraint(
            "(tipo != 'transferencia_interna') OR (cuenta_destino_id IS NOT NULL AND cuenta_destino_id != cuenta_id)",
            name='check_movimiento_cuenta_transferencia_interna'
        ),
        sa.Index('ix_movimiento_cuenta_fecha_tipo', fecha_valor, tipo),
        sa.Index('ix_movimiento_cuenta_usuario_fecha', usuario_id, fecha_valor),
        sa.Index('ix_movimiento_cuenta_referencia', referencia),
        sa.Index('ix_movimiento_cuenta_descripcion_search', sa.func.lower(descripcion)),
        sa.Index('ix_movimiento_cuenta_transferencia', tipo, cuenta_destino_id),
    )


# ================================================================
# MÓDULO DE INVENTARIO - KARDEX
# ================================================================

class TipoMovimientoInventarioEnum(str, Enum):
    ENTRADA = "ENTRADA"
    SALIDA = "SALIDA"
    AJUSTE = "AJUSTE"
    TRANSFERENCIA = "TRANSFERENCIA"
    VENTA = "VENTA"
    COMPRA = "COMPRA"


class MovimientoInventarioModel(Base):
    """
    Modelo ORM para movimientos de inventario (Kardex).

    Registra todos los movimientos de productos (entradas, salidas, ajustes,
    transferencias, ventas, compras) para mantener trazabilidad completa.
    """
    __tablename__ = "movimientos_inventario"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )
    fecha: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    tipo: Mapped[TipoMovimientoInventarioEnum] = mapped_column(
        SQLEnum(TipoMovimientoInventarioEnum, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True
    )

    # Documento de referencia
    doc_tipo: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    doc_ref: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    # Bodegas (opcional para transferencias)
    bodega_origen_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=True,
        index=True
    )
    bodega_destino_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=True,
        index=True
    )

    # Cantidades
    cantidad_in: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad_in >= 0', name='check_cantidad_in_no_negativa'),
        default=0,
        nullable=False
    )
    cantidad_out: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad_out >= 0', name='check_cantidad_out_no_negativa'),
        default=0,
        nullable=False
    )

    # Valores
    costo_unitario: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        CheckConstraint('costo_unitario > 0', name='check_costo_unitario_positivo'),
        nullable=False
    )

    # Saldos calculados (para optimización de consultas)
    saldo_anterior: Mapped[int] = mapped_column(Integer, nullable=True)
    saldo_nuevo: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('saldo_nuevo >= 0', name='check_saldo_nuevo_no_negativo'),
        nullable=True
    )

    # Usuario responsable
    usuario_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    # Observaciones
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )

    # Relaciones
    producto = relationship("ProductoModel", foreign_keys=[producto_id])
    bodega_origen = relationship("BranchModel", foreign_keys=[bodega_origen_id])
    bodega_destino = relationship("BranchModel", foreign_keys=[bodega_destino_id])
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    creator = relationship("UserModel", foreign_keys=[created_by])
    updater = relationship("UserModel", foreign_keys=[updated_by])

    # Índices y constraints
    __table_args__ = (
        # Constraint: al menos una cantidad debe ser mayor a 0
        CheckConstraint(
            'cantidad_in > 0 OR cantidad_out > 0',
            name='check_al_menos_una_cantidad'
        ),
        # Constraint: no se puede tener entrada y salida simultáneamente
        CheckConstraint(
            'NOT (cantidad_in > 0 AND cantidad_out > 0)',
            name='check_no_entrada_y_salida_simultanea'
        ),

        # Índices para consultas frecuentes de kardex
        sa.Index('ix_movimiento_inventario_producto_fecha', 'producto_id', 'fecha'),
        sa.Index('ix_movimiento_inventario_producto_tipo', 'producto_id', 'tipo'),
        sa.Index('ix_movimiento_inventario_bodega_origen_fecha', 'bodega_origen_id', 'fecha'),
        sa.Index('ix_movimiento_inventario_bodega_destino_fecha', 'bodega_destino_id', 'fecha'),
        sa.Index('ix_movimiento_inventario_doc_ref', 'doc_tipo', 'doc_ref'),
        sa.Index('ix_movimiento_inventario_usuario_fecha', 'usuario_id', 'fecha'),
        sa.Index('ix_movimiento_inventario_tipo_fecha', 'tipo', 'fecha'),

        # Índice compuesto para kardex optimizado
        sa.Index(
            'ix_movimiento_inventario_kardex_optimizado',
            'producto_id', 'bodega_origen_id', 'bodega_destino_id', 'fecha'
        ),
    )


# ================================
# MÓDULO DE TRANSACCIONES
# ================================

class TipoTransaccionEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"
    TRANSFERENCIA = "transferencia"
    VENTA = "venta"
    COMPRA = "compra"
    AJUSTE_INVENTARIO = "ajuste_inventario"
    DEVOLUCION = "devolucion"


class EstadoTransaccionEnum(str, Enum):
    REGISTRADO = "registrado"
    CONFIRMADO = "confirmado"
    ANULADO = "anulado"


class OrigenTransaccionEnum(str, Enum):
    CAJA = "caja"
    BANCO = "banco"
    SISTEMA = "sistema"


class ReferenciaTransaccionEnum(str, Enum):
    PEDIDO = "pedido"
    FACTURA_COMPRA = "factura_compra"
    FACTURA_VENTA = "factura_venta"
    AJUSTE = "ajuste"
    OTRO = "otro"


class MonedaTransaccionEnum(str, Enum):
    GTQ = "GTQ"
    USD = "USD"


class MovimientoInventarioDetalleEnum(str, Enum):
    INGRESO = "ingreso"
    EGRESO = "egreso"
    NINGUNO = "ninguno"


class TransaccionModel(Base):
    """Modelo ORM para transacciones económicas y operativas"""
    __tablename__ = "transacciones"

    # Identificación
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_transaccion: Mapped[str] = mapped_column(
        String(30), unique=True, index=True, nullable=False
    )

    # Clasificación
    tipo: Mapped[TipoTransaccionEnum] = mapped_column(
        SQLEnum(TipoTransaccionEnum), nullable=False, index=True
    )
    subtipo: Mapped[str] = mapped_column(String(50), nullable=True)
    estado: Mapped[EstadoTransaccionEnum] = mapped_column(
        SQLEnum(EstadoTransaccionEnum), nullable=False, index=True,
        default=EstadoTransaccionEnum.REGISTRADO
    )
    origen: Mapped[OrigenTransaccionEnum] = mapped_column(
        SQLEnum(OrigenTransaccionEnum), nullable=False, index=True
    )

    # Relaciones principales
    sucursal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id"), nullable=False, index=True
    )
    caja_origen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cajas.id"), nullable=True, index=True
    )
    caja_destino_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cajas.id"), nullable=True, index=True
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clientes.id"), nullable=True, index=True
    )
    proveedor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("proveedores.id"), nullable=True, index=True
    )

    # Referencias externas
    referencia_tipo: Mapped[ReferenciaTransaccionEnum] = mapped_column(
        SQLEnum(ReferenciaTransaccionEnum), nullable=True
    )
    referencia_id: Mapped[str] = mapped_column(String(100), nullable=True, index=True)

    # Montos
    moneda: Mapped[MonedaTransaccionEnum] = mapped_column(
        SQLEnum(MonedaTransaccionEnum), nullable=False, default=MonedaTransaccionEnum.GTQ
    )
    tipo_cambio: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=True
    )
    monto_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    # Información adicional
    descripcion: Mapped[str] = mapped_column(Text, nullable=True)
    comprobante_url: Mapped[str] = mapped_column(String(500), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, nullable=True)

    # Control
    fecha: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, index=True, default=func.now()
    )
    is_reconciled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=True, index=True
    )

    # Auditoría y soft delete
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True, default=None)
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    updated_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )
    deleted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )

    # Relaciones
    sucursal = relationship("BranchModel", foreign_keys=[sucursal_id])
    caja_origen = relationship("CajaModel", foreign_keys=[caja_origen_id])
    caja_destino = relationship("CajaModel", foreign_keys=[caja_destino_id])
    cliente = relationship("ClienteModel", foreign_keys=[cliente_id])
    proveedor = relationship("ProveedorModel", foreign_keys=[proveedor_id])
    usuario_creador = relationship("UserModel", foreign_keys=[created_by])
    usuario_actualizador = relationship("UserModel", foreign_keys=[updated_by])
    usuario_eliminador = relationship("UserModel", foreign_keys=[deleted_by])

    # Relación con detalles
    detalles = relationship("TransaccionDetalleModel", back_populates="transaccion", cascade="all, delete-orphan")

    __table_args__ = (
        # Constraints de negocio
        CheckConstraint('monto_total > 0', name='check_monto_total_positive'),
        CheckConstraint(
            '(moneda = "GTQ" AND tipo_cambio IS NULL) OR (moneda != "GTQ" AND tipo_cambio IS NOT NULL AND tipo_cambio > 0)',
            name='check_tipo_cambio_consistency'
        ),
        CheckConstraint(
            '(tipo != "transferencia") OR (caja_origen_id IS NOT NULL AND caja_destino_id IS NOT NULL AND caja_origen_id != caja_destino_id)',
            name='check_transferencia_cajas_diferentes'
        ),

        # Índices para consultas frecuentes
        sa.Index('ix_transaccion_numero', 'numero_transaccion'),
        sa.Index('ix_transaccion_fecha', 'fecha'),
        sa.Index('ix_transaccion_tipo_estado', 'tipo', 'estado'),
        sa.Index('ix_transaccion_sucursal_fecha', 'sucursal_id', 'fecha'),
        sa.Index('ix_transaccion_caja_origen', 'caja_origen_id'),
        sa.Index('ix_transaccion_caja_destino', 'caja_destino_id'),
        sa.Index('ix_transaccion_cliente', 'cliente_id'),
        sa.Index('ix_transaccion_proveedor', 'proveedor_id'),
        sa.Index('ix_transaccion_referencia', 'referencia_tipo', 'referencia_id'),
        sa.Index('ix_transaccion_idempotency', 'idempotency_key'),

        # Índices compuestos para reportes
        sa.Index('ix_transaccion_reporte_fecha_tipo', 'fecha', 'tipo', 'estado'),
        sa.Index('ix_transaccion_reporte_sucursal_tipo', 'sucursal_id', 'tipo', 'fecha'),
        sa.Index('ix_transaccion_flujo_caja', 'caja_origen_id', 'fecha', 'estado'),
    )


class TransaccionDetalleModel(Base):
    """Modelo ORM para detalles de transacciones que afectan inventario"""
    __tablename__ = "transaccion_detalles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transaccion_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transacciones.id"), nullable=False, index=True
    )

    # Descripción del movimiento
    concepto: Mapped[str] = mapped_column(String(120), nullable=False)

    # Relaciones de inventario
    producto_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("productos.id"), nullable=True, index=True
    )
    bodega_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id"), nullable=True, index=True
    )
    movimiento_inventario: Mapped[MovimientoInventarioDetalleEnum] = mapped_column(
        SQLEnum(MovimientoInventarioDetalleEnum), nullable=False, index=True
    )

    # Cantidades y precios
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False, default=0)
    precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    impuesto: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    total_linea: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # Información adicional
    notas: Mapped[str] = mapped_column(Text, nullable=True)

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Relaciones
    transaccion = relationship("TransaccionModel", back_populates="detalles")
    producto = relationship("ProductoModel", foreign_keys=[producto_id])
    bodega = relationship("BranchModel", foreign_keys=[bodega_id])

    __table_args__ = (
        # Constraints de negocio
        CheckConstraint('cantidad >= 0', name='check_cantidad_non_negative'),
        CheckConstraint('precio_unitario >= 0', name='check_precio_unitario_non_negative'),
        CheckConstraint('total_linea = subtotal + impuesto', name='check_total_linea_calculation'),
        CheckConstraint(
            '(producto_id IS NULL AND movimiento_inventario = "ninguno") OR (producto_id IS NOT NULL AND movimiento_inventario != "ninguno")',
            name='check_producto_movimiento_consistency'
        ),

        # Índices
        sa.Index('ix_detalle_transaccion', 'transaccion_id'),
        sa.Index('ix_detalle_producto', 'producto_id'),
        sa.Index('ix_detalle_movimiento', 'movimiento_inventario'),
        sa.Index('ix_detalle_bodega', 'bodega_id'),
    )


# ========================
# MODELOS DE VENTAS
# ========================

class EstadoVentaEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    EN_CAMINO = "en_camino"
    ENTREGADO = "entregado"
    CERRADO = "cerrado"
    ANULADO = "anulado"


class TipoVentaEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA = "transferencia"


class OrigenVentaEnum(str, Enum):
    ONLINE = "ONLINE"
    PRESENCIAL = "PRESENCIAL"
    TELEFONO = "TELEFONO"


class VentaModel(Base):
    """
    Modelo ORM para el encabezado de ventas.

    Representa una venta con control de estados, cálculos automáticos,
    y preparación para integración fiscal guatemalteca.
    """
    __tablename__ = "ventas"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_venta: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
        comment="Formato YYYYMM0000000001"
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clientes.id"),
        nullable=False,
        index=True
    )
    vendedor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )
    sucursal_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=False,
        index=True
    )
    caja_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cajas.id"),
        nullable=False,
        index=True
    )
    pedido_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("pedidos.id"),
        nullable=True,
        index=True,
        comment="ID del pedido origen (solo para ventas online)"
    )
    fecha_venta: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
        default=func.now()
    )

    # Campos de configuración
    estado: Mapped[EstadoVentaEnum] = mapped_column(
        SQLEnum(EstadoVentaEnum),
        default=EstadoVentaEnum.CREADO,
        nullable=False,
        index=True
    )
    tipo_venta: Mapped[TipoVentaEnum] = mapped_column(
        SQLEnum(TipoVentaEnum),
        default=TipoVentaEnum.CONTADO,
        nullable=False,
        index=True
    )
    origen_venta: Mapped[OrigenVentaEnum] = mapped_column(
        SQLEnum(OrigenVentaEnum),
        default=OrigenVentaEnum.PRESENCIAL,
        nullable=False,
        index=True,
        comment="Origen de la venta: ONLINE, PRESENCIAL, TELEFONO"
    )
    porcentaje_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('12.00'),
        nullable=False,
        comment="Porcentaje de impuesto parametrizable"
    )

    # Campos calculados automáticamente
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )
    total_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )

    # Campos opcionales
    observaciones: Mapped[str] = mapped_column(Text, nullable=True)

    # Campos fiscales preparados para SAT Guatemala
    serie_factura: Mapped[str] = mapped_column(String(10), nullable=True, index=True)
    numero_factura: Mapped[str] = mapped_column(String(20), nullable=True, index=True)
    uuid_factura: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    fecha_autorizacion_sat: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Campos de control de procesamiento
    procesado_inventario: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Flag si ya se descontó stock"
    )
    procesado_caja: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Flag si ya se registró en caja"
    )

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        nullable=False,
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    updated_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    deleted_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    # Relaciones
    cliente = relationship("ClienteModel", foreign_keys=[cliente_id])
    vendedor = relationship("UserModel", foreign_keys=[vendedor_id])
    sucursal = relationship("BranchModel", foreign_keys=[sucursal_id])
    caja = relationship("CajaModel", foreign_keys=[caja_id])
    pedido = relationship("PedidoModel", foreign_keys=[pedido_id])
    detalles = relationship(
        "DetalleVentaModel",
        back_populates="venta",
        cascade="all, delete-orphan"
    )

    # Constraints y validaciones
    __table_args__ = (
        # Validaciones de negocio
        CheckConstraint(
            'porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100',
            name='check_porcentaje_impuesto_range'
        ),
        CheckConstraint(
            'subtotal >= 0',
            name='check_subtotal_non_negative'
        ),
        CheckConstraint(
            'total_descuento >= 0',
            name='check_total_descuento_non_negative'
        ),
        CheckConstraint(
            'total_impuesto >= 0',
            name='check_total_impuesto_non_negative'
        ),
        CheckConstraint(
            'total >= 0',
            name='check_total_non_negative'
        ),

        # Validación del formato de número de venta
        CheckConstraint(
            "numero_venta REGEXP '^[0-9]{4}(0[1-9]|1[0-2])[0-9]{10}$'",
            name='check_numero_venta_format'
        ),

        # Índices para búsquedas frecuentes
        sa.Index('ix_venta_numero', 'numero_venta'),
        sa.Index('ix_venta_fecha', 'fecha_venta'),
        sa.Index('ix_venta_estado', 'estado'),
        sa.Index('ix_venta_tipo', 'tipo_venta'),
        sa.Index('ix_venta_cliente', 'cliente_id'),
        sa.Index('ix_venta_vendedor', 'vendedor_id'),
        sa.Index('ix_venta_sucursal', 'sucursal_id'),
        sa.Index('ix_venta_caja', 'caja_id'),
        sa.Index('ix_venta_total', 'total'),
        sa.Index('ix_venta_procesado_inv', 'procesado_inventario'),
        sa.Index('ix_venta_procesado_caja', 'procesado_caja'),

        # Índices compuestos para reportes
        sa.Index('ix_venta_fecha_sucursal', 'fecha_venta', 'sucursal_id'),
        sa.Index('ix_venta_fecha_estado', 'fecha_venta', 'estado'),
        sa.Index('ix_venta_vendedor_fecha', 'vendedor_id', 'fecha_venta'),
        sa.Index('ix_venta_cliente_fecha', 'cliente_id', 'fecha_venta'),

        # Índice para facturación fiscal
        sa.Index('ix_venta_serie_numero', 'serie_factura', 'numero_factura'),
        sa.Index('ix_venta_uuid_sat', 'uuid_factura'),
    )


class DetalleVentaModel(Base):
    """
    Modelo ORM para los detalles/items de venta.

    Cada detalle representa un producto vendido con su cantidad,
    precio, descuentos e impuestos calculados automáticamente.
    """
    __tablename__ = "detalle_ventas"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    venta_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ventas.id"),
        nullable=False,
        index=True
    )
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )
    descripcion_producto: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Descripción al momento de venta"
    )
    cantidad: Mapped[Decimal] = mapped_column(
        Numeric(10, 3),
        nullable=False,
        comment="Cantidad vendida"
    )
    precio_unitario: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="Precio al momento de venta"
    )

    # Campos de descuento
    porcentaje_descuento: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    valor_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Calculado automáticamente"
    )

    # Campos de impuesto
    porcentaje_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('12.00'),
        nullable=False,
        comment="Heredado de encabezado o específico"
    )
    valor_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Calculado automáticamente"
    )

    # Campos calculados
    subtotal_antes_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="(precio_unitario * cantidad) - valor_descuento"
    )
    subtotal_item: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True,
        comment="subtotal_antes_impuesto + valor_impuesto"
    )

    # Relaciones
    venta = relationship("VentaModel", back_populates="detalles")
    producto = relationship("ProductoModel", foreign_keys=[producto_id])

    # Constraints y validaciones
    __table_args__ = (
        # Validaciones de negocio
        CheckConstraint(
            'cantidad > 0',
            name='check_detalle_cantidad_positive'
        ),
        CheckConstraint(
            'precio_unitario > 0',
            name='check_detalle_precio_positive'
        ),
        CheckConstraint(
            'porcentaje_descuento >= 0 AND porcentaje_descuento <= 100',
            name='check_detalle_porcentaje_descuento_range'
        ),
        CheckConstraint(
            'porcentaje_impuesto >= 0 AND porcentaje_impuesto <= 100',
            name='check_detalle_porcentaje_impuesto_range'
        ),
        CheckConstraint(
            'valor_descuento >= 0',
            name='check_detalle_valor_descuento_non_negative'
        ),
        CheckConstraint(
            'valor_impuesto >= 0',
            name='check_detalle_valor_impuesto_non_negative'
        ),
        CheckConstraint(
            'subtotal_antes_impuesto >= 0',
            name='check_detalle_subtotal_antes_impuesto_non_negative'
        ),
        CheckConstraint(
            'subtotal_item >= 0',
            name='check_detalle_subtotal_item_non_negative'
        ),

        # Índices para consultas frecuentes
        sa.Index('ix_detalle_venta', 'venta_id'),
        sa.Index('ix_detalle_producto', 'producto_id'),
        sa.Index('ix_detalle_subtotal', 'subtotal_item'),

        # Índices compuestos para reportes
        sa.Index('ix_detalle_venta_producto', 'venta_id', 'producto_id'),
        sa.Index('ix_detalle_producto_cantidad', 'producto_id', 'cantidad'),
    )


# ========================
# MODELOS DE CARRITO TEMPORAL
# ========================

class CarritoModel(Base):
    """
    Modelo ORM para Carrito temporal de compras.

    Representa un carrito de compras temporal asociado a un cliente
    que se convertirá en una venta al finalizar la compra.
    """
    __tablename__ = "carritos"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clientes.id"),
        nullable=False,
        index=True
    )

    # Totales calculados
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('subtotal >= 0', name='check_carrito_subtotal_non_negative'),
        default=Decimal('0.00'),
        nullable=False
    )
    impuestos: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('impuestos >= 0', name='check_carrito_impuestos_non_negative'),
        default=Decimal('0.00'),
        nullable=False
    )
    descuentos: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('descuentos >= 0', name='check_carrito_descuentos_non_negative'),
        default=Decimal('0.00'),
        nullable=False
    )
    total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('total >= 0', name='check_carrito_total_non_negative'),
        default=Decimal('0.00'),
        nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=True, index=True
    )

    # Relaciones
    cliente = relationship("ClienteModel", foreign_keys=[cliente_id])
    items = relationship("CarritoItemModel", back_populates="carrito", cascade="all, delete-orphan")

    # Configuración de tabla
    __table_args__ = (
        # Un cliente solo puede tener un carrito activo
        sa.Index('ix_carrito_cliente_activo', 'cliente_id', unique=True),
        sa.Index('ix_carrito_expires', 'expires_at'),
        sa.Index('ix_carrito_total', 'total'),
    )


class CarritoItemModel(Base):
    """
    Modelo ORM para items del carrito temporal.
    """
    __tablename__ = "carrito_items"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    carrito_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("carritos.id"),
        nullable=False,
        index=True
    )
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )

    # Información del producto (snapshot para evitar cambios)
    nombre_producto: Mapped[str] = mapped_column(String(200), nullable=False)
    codigo_producto: Mapped[str] = mapped_column(String(50), nullable=True)
    precio_unitario: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        CheckConstraint('precio_unitario >= 0', name='check_carrito_item_precio_non_negative'),
        nullable=False
    )
    imagen_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # Cantidad y totales
    cantidad: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad > 0', name='check_carrito_item_cantidad_positive'),
        nullable=False
    )
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        CheckConstraint('subtotal >= 0', name='check_carrito_item_subtotal_non_negative'),
        nullable=False
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Relaciones
    carrito = relationship("CarritoModel", back_populates="items")
    producto = relationship("ProductoModel", foreign_keys=[producto_id])

    # Configuración de tabla
    __table_args__ = (
        # Un producto solo puede estar una vez en el mismo carrito
        sa.Index('ix_carrito_item_unique', 'carrito_id', 'producto_id', unique=True),
        sa.Index('ix_carrito_item_cantidad', 'cantidad'),
        sa.Index('ix_carrito_item_subtotal', 'subtotal'),
    )


# ========================
# MODELOS DE PEDIDOS/ÓRDENES
# ========================

class PedidoModel(Base):
    """
    Modelo ORM para Pedidos/Órdenes de clientes.

    Representa un pedido realizado por un cliente a través del e-commerce,
    con diferentes métodos de pago y estados de procesamiento.
    """
    __tablename__ = "pedidos"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_pedido: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="Número único de pedido generado automáticamente"
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clientes.id"),
        nullable=False,
        index=True
    )

    # Estado del pedido
    estado: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDIENTE",
        index=True,
        comment="PENDIENTE, PENDIENTE_VALIDACION, CONFIRMADO, EN_PREPARACION, EN_CAMINO, ENTREGADO, CANCELADO"
    )

    # Método de pago
    metodo_pago: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="contraentrega, transferencia"
    )

    # Datos de entrega (JSON)
    datos_entrega: Mapped[str] = mapped_column(
        JSON,
        nullable=False,
        comment="Datos de entrega: nombre, telefono, direccion, comentarios"
    )

    # Totales en centavos para precisión
    subtotal: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('subtotal >= 0', name='check_pedido_subtotal_non_negative'),
        nullable=False,
        comment="Subtotal en centavos"
    )
    costo_envio: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('costo_envio >= 0', name='check_pedido_envio_non_negative'),
        nullable=False,
        default=0,
        comment="Costo de envío en centavos"
    )
    descuentos: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('descuentos >= 0', name='check_pedido_descuentos_non_negative'),
        nullable=False,
        default=0,
        comment="Descuentos aplicados en centavos"
    )
    impuestos: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('impuestos >= 0', name='check_pedido_impuestos_non_negative'),
        nullable=False,
        default=0,
        comment="Impuestos en centavos"
    )
    total: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('total >= 0', name='check_pedido_total_non_negative'),
        nullable=False,
        comment="Total final en centavos"
    )

    # Comentarios y observaciones
    comentarios_cliente: Mapped[str] = mapped_column(Text, nullable=True)
    comentarios_admin: Mapped[str] = mapped_column(Text, nullable=True)
    notas_internas: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    fecha_pedido: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    fecha_confirmacion: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    fecha_entrega_estimada: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    fecha_entrega_real: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Comprobante de pago (para transferencias)
    ruta_comprobante: Mapped[str] = mapped_column(
        String(500), nullable=True,
        comment="URL del comprobante de pago en MinIO/S3"
    )

    # Campos de auditoría
    procesado_por: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=True
    )

    # Relaciones
    cliente = relationship("ClienteModel", back_populates="pedidos")
    items = relationship("PedidoItemModel", back_populates="pedido", cascade="all, delete-orphan")
    comprobantes = relationship("ComprobanteTransferenciaModel", back_populates="pedido", cascade="all, delete-orphan")
    procesador = relationship("UserModel", foreign_keys=[procesado_por])

    # Configuración de tabla
    __table_args__ = (
        sa.Index('ix_pedido_estado_fecha', 'estado', 'fecha_pedido'),
        sa.Index('ix_pedido_metodo_pago', 'metodo_pago'),
        sa.Index('ix_pedido_total', 'total'),
    )


class PedidoItemModel(Base):
    """
    Modelo ORM para Items/Productos de un pedido.

    Cada item representa un producto específico con su cantidad,
    precio y totales al momento del pedido (snapshot).
    """
    __tablename__ = "pedido_items"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pedido_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("pedidos.id"),
        nullable=False,
        index=True
    )
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )

    # Snapshot del producto al momento del pedido
    nombre_producto: Mapped[str] = mapped_column(String(200), nullable=False)
    codigo_producto: Mapped[str] = mapped_column(String(50), nullable=True)
    imagen_url: Mapped[str] = mapped_column(String(500), nullable=True)
    descripcion_producto: Mapped[str] = mapped_column(Text, nullable=True)

    # Precios y cantidades en centavos
    precio_unitario: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('precio_unitario >= 0', name='check_pedido_item_precio_non_negative'),
        nullable=False,
        comment="Precio unitario en centavos"
    )
    cantidad: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint('cantidad > 0', name='check_pedido_item_cantidad_positive'),
        nullable=False
    )
    subtotal: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('subtotal >= 0', name='check_pedido_item_subtotal_non_negative'),
        nullable=False,
        comment="Subtotal (precio_unitario * cantidad) en centavos"
    )

    # Descuentos e impuestos específicos del item
    descuento_unitario: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('descuento_unitario >= 0', name='check_pedido_item_descuento_non_negative'),
        nullable=False,
        default=0,
        comment="Descuento por unidad en centavos"
    )
    impuesto_unitario: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('impuesto_unitario >= 0', name='check_pedido_item_impuesto_non_negative'),
        nullable=False,
        default=0,
        comment="Impuesto por unidad en centavos"
    )

    # Total final del item
    total: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('total >= 0', name='check_pedido_item_total_non_negative'),
        nullable=False,
        comment="Total final del item en centavos"
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    # Relaciones
    pedido = relationship("PedidoModel", back_populates="items")
    producto = relationship("ProductoModel", foreign_keys=[producto_id])

    # Configuración de tabla
    __table_args__ = (
        sa.Index('ix_pedido_item_cantidad', 'cantidad'),
        sa.Index('ix_pedido_item_total', 'total'),
    )


class ComprobanteTransferenciaModel(Base):
    """
    Modelo ORM para Comprobantes de Transferencia Bancaria.

    Almacena los comprobantes subidos por clientes para validar
    pagos por transferencia bancaria.
    """
    __tablename__ = "comprobantes_transferencia"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pedido_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("pedidos.id"),
        nullable=False,
        index=True
    )

    # Datos de la transferencia
    numero_transferencia: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Número de referencia de la transferencia"
    )
    fecha_transferencia: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        comment="Fecha cuando se realizó la transferencia"
    )
    monto_transferido: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint('monto_transferido > 0', name='check_comprobante_monto_positive'),
        nullable=False,
        comment="Monto transferido en centavos"
    )

    # Archivo del comprobante
    nombre_archivo: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Nombre del archivo del comprobante"
    )
    ruta_archivo: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Ruta completa del archivo almacenado"
    )
    tipo_archivo: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Tipo MIME del archivo (image/jpeg, image/png, etc.)"
    )
    tamaño_archivo: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Tamaño del archivo en bytes"
    )

    # Estado de validación
    estado_validacion: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDIENTE",
        index=True,
        comment="PENDIENTE, APROBADO, RECHAZADO"
    )

    # Datos de validación
    validado_por: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    fecha_validacion: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    comentarios_validacion: Mapped[str] = mapped_column(Text, nullable=True)
    motivo_rechazo: Mapped[str] = mapped_column(Text, nullable=True)

    # Comentarios del cliente
    comentarios_cliente: Mapped[str] = mapped_column(Text, nullable=True)

    # Timestamps
    fecha_subida: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=True
    )

    # Relaciones
    pedido = relationship("PedidoModel", back_populates="comprobantes")
    validador = relationship("UserModel", foreign_keys=[validado_por])

    # Configuración de tabla
    __table_args__ = (
        sa.Index('ix_comprobante_estado_fecha', 'estado_validacion', 'fecha_subida'),
        sa.Index('ix_comprobante_fecha_transferencia', 'fecha_transferencia'),
        sa.Index('ix_comprobante_monto', 'monto_transferido'),
    )


class ConfiguracionModel(Base):
    __tablename__ = "configuraciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    nombre_empresa: Mapped[str] = mapped_column(String(255), nullable=False)
    logo_url: Mapped[str] = mapped_column(String(500), nullable=True)
    telefono: Mapped[str] = mapped_column(String(50), nullable=True)
    correo: Mapped[str] = mapped_column(String(150), nullable=True)
    direccion: Mapped[str] = mapped_column(Text, nullable=True)
    moneda: Mapped[str] = mapped_column(String(10), default='GTQ', nullable=False)
    facebook_url: Mapped[str] = mapped_column(String(300), nullable=True)
    instagram_url: Mapped[str] = mapped_column(String(300), nullable=True)
    tiktok_url: Mapped[str] = mapped_column(String(300), nullable=True)
    terms_url: Mapped[str] = mapped_column(String(300), nullable=True)
    privacy_url: Mapped[str] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relación con historial
    historial: Mapped[list["ConfiguracionHistorialModel"]] = relationship(
        "ConfiguracionHistorialModel", back_populates="configuracion", cascade="all, delete-orphan"
    )


class ConfiguracionHistorialModel(Base):
    __tablename__ = "configuraciones_historial"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    configuracion_id: Mapped[int] = mapped_column(Integer, ForeignKey('configuraciones.id'), nullable=False)
    campo_modificado: Mapped[str] = mapped_column(String(100), nullable=False)
    valor_anterior: Mapped[str] = mapped_column(Text, nullable=True)
    valor_nuevo: Mapped[str] = mapped_column(Text, nullable=True)
    usuario_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), nullable=False
    )

    # Relaciones
    configuracion: Mapped["ConfiguracionModel"] = relationship(
        "ConfiguracionModel", back_populates="historial"
    )
    usuario: Mapped["UserModel"] = relationship("UserModel")

# ========================
# Modelos de Compras
# ========================

class EstadoCompraEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    RECIBIDO = "recibido"
    CERRADO = "cerrado"
    ANULADO = "anulado"


class TipoCompraEnum(str, Enum):
    CONTADO = "contado"
    CREDITO = "credito"
    TRANSFERENCIA = "transferencia"


class CompraModel(Base):
    """
    Modelo ORM para el encabezado de compras.

    Representa una compra a proveedores con control de estados,
    cálculos automáticos, y procesamiento de inventario y caja.
    """
    __tablename__ = "compras"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_compra: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
        comment="Formato YYYYMM0000000001"
    )
    proveedor_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("proveedores.id"),
        nullable=False,
        index=True
    )
    comprador_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
        comment="Usuario que realiza la compra"
    )
    sucursal_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=False,
        index=True
    )
    caja_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("cajas.id"),
        nullable=False,
        index=True
    )
    fecha_compra: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
        default=func.now()
    )

    # Campos de configuración
    estado: Mapped[EstadoCompraEnum] = mapped_column(
        SQLEnum(EstadoCompraEnum),
        default=EstadoCompraEnum.CREADO,
        nullable=False,
        index=True
    )
    tipo_compra: Mapped[TipoCompraEnum] = mapped_column(
        SQLEnum(TipoCompraEnum),
        default=TipoCompraEnum.CONTADO,
        nullable=False,
        index=True
    )
    porcentaje_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('12.00'),
        nullable=False,
        comment="Porcentaje de impuesto parametrizable"
    )

    # Campos calculados automáticamente
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )
    total_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )

    # Campos opcionales
    observaciones: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )
    numero_factura_proveedor: Mapped[str] = mapped_column(
        String(100),
        nullable=True,
        comment="Número de factura del proveedor"
    )
    fecha_vencimiento: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        comment="Fecha de vencimiento para compras a crédito"
    )

    # Campos de facturación electrónica (FEL)
    serie_factura: Mapped[str] = mapped_column(
        String(10),
        nullable=True,
        index=True,
        comment="Serie de la factura"
    )
    numero_factura: Mapped[str] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Número de factura"
    )
    uuid_factura: Mapped[str] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        comment="UUID de factura electrónica SAT"
    )
    fecha_autorizacion_sat: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        comment="Fecha de autorización SAT"
    )

    # Campos de control de procesamiento
    procesado_inventario: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Si ya se procesó la entrada de inventario"
    )
    procesado_caja: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Si ya se procesó la salida de caja"
    )

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    updated_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        default=None
    )
    deleted_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        default=None
    )

    # Relaciones
    detalles: Mapped[List["DetalleCompraModel"]] = relationship(
        "DetalleCompraModel",
        back_populates="compra",
        cascade="all, delete-orphan"
    )
    proveedor: Mapped["ProveedorModel"] = relationship("ProveedorModel")
    comprador: Mapped["UserModel"] = relationship(
        "UserModel",
        foreign_keys=[comprador_id]
    )
    sucursal: Mapped["BranchModel"] = relationship("BranchModel")
    caja: Mapped["CajaModel"] = relationship("CajaModel")

    # Índices adicionales
    __table_args__ = (
        sa.Index('ix_compras_fecha_estado', 'fecha_compra', 'estado'),
        sa.Index('ix_compras_proveedor_fecha', 'proveedor_id', 'fecha_compra'),
        sa.Index('ix_compras_sucursal_fecha', 'sucursal_id', 'fecha_compra'),
    )


class DetalleCompraModel(Base):
    """
    Modelo ORM para los detalles/items de compra.

    Cada detalle representa un producto comprado con su cantidad,
    costo, descuentos e impuestos calculados automáticamente.
    """
    __tablename__ = "detalle_compras"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    compra_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("compras.id"),
        nullable=False,
        index=True
    )
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )
    descripcion_producto: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Descripción al momento de compra"
    )
    cantidad: Mapped[Decimal] = mapped_column(
        Numeric(10, 3),
        nullable=False,
        comment="Cantidad comprada"
    )
    costo_unitario: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="Costo unitario al momento de compra"
    )

    # Campos de descuento
    porcentaje_descuento: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    valor_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Calculado automáticamente"
    )

    # Campos de impuesto
    porcentaje_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('12.00'),
        nullable=False,
        comment="Heredado de encabezado o específico"
    )
    valor_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Calculado automáticamente"
    )

    # Campos de totales calculados
    subtotal_antes_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Subtotal después de descuento, antes de impuesto"
    )
    subtotal_item: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        comment="Total del item incluyendo impuesto"
    )

    # Relaciones
    compra: Mapped["CompraModel"] = relationship(
        "CompraModel",
        back_populates="detalles"
    )
    producto: Mapped["ProductoModel"] = relationship("ProductoModel")

    # Índices adicionales
    __table_args__ = (
        sa.Index('ix_detalle_compras_compra_producto', 'compra_id', 'producto_id'),
    )


# ========================
# MODELOS DE NOTIFICACIONES
# ========================

class TipoNotificacionEnum(str, Enum):
    """Tipos de notificaciones del sistema"""
    STOCK_BAJO = "stock_bajo"
    STOCK_CRITICO = "stock_critico"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class RolNotificacionEnum(str, Enum):
    """Roles para notificaciones - debe coincidir con los valores de la tabla"""
    ADMIN = "admin"
    MANAGER = "manager"
    SALES = "sales"


class NotificacionModel(Base):
    """
    Modelo ORM para notificaciones del sistema.

    Las notificaciones pueden dirigirse a:
    - Un usuario específico (usuario_id != NULL, rol = NULL)
    - Todos los usuarios con un rol (usuario_id = NULL, rol != NULL)

    Ejemplos de uso:
    - Alertas de stock bajo por producto
    - Notificaciones de pedidos pendientes
    - Avisos de sistema
    """
    __tablename__ = "notificaciones"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tipo: Mapped[TipoNotificacionEnum] = mapped_column(
        SQLEnum(TipoNotificacionEnum),
        nullable=False,
        index=True,
        comment="Tipo de notificación: stock_bajo, stock_critico, info, warning, etc."
    )
    titulo: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Título breve de la notificación"
    )
    mensaje: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Mensaje completo de la notificación"
    )

    # Destinatario (usuario específico O rol)
    usuario_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="Si es NULL y rol no es NULL, se notifica a todos los usuarios con ese rol"
    )
    # Usar String en lugar de Enum para evitar problemas de validación
    rol: Mapped[str] = mapped_column(
        String(20),
        nullable=True,
        index=True,
        comment="Si es NULL y usuario_id no es NULL, se notifica solo a ese usuario. Valores: admin, manager, sales"
    )

    # Estado de lectura
    leida: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Si la notificación ha sido leída"
    )
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="Fecha y hora de creación de la notificación"
    )
    fecha_lectura: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        comment="Fecha y hora cuando se leyó la notificación"
    )

    # Relación con producto (para notificaciones de stock)
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Producto relacionado (para notificaciones de stock)"
    )

    # Metadata adicional en JSON
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        comment="Información adicional en formato JSON"
    )

    # Relaciones
    usuario = relationship("UserModel", foreign_keys=[usuario_id])
    producto = relationship("ProductoModel", foreign_keys=[producto_id])

    # Constraints e índices
    __table_args__ = (
        # Constraint: debe tener usuario_id O rol, no ambos ni ninguno
        CheckConstraint(
            '(usuario_id IS NOT NULL AND rol IS NULL) OR (usuario_id IS NULL AND rol IS NOT NULL)',
            name='check_usuario_o_rol'
        ),
        # Índices compuestos para consultas frecuentes
        sa.Index('ix_notificaciones_usuario_leida', 'usuario_id', 'leida', 'fecha_creacion'),
        sa.Index('ix_notificaciones_rol_leida', 'rol', 'leida', 'fecha_creacion'),
        sa.Index('ix_notificaciones_tipo_fecha', 'tipo', 'fecha_creacion'),
        sa.Index('ix_notificaciones_producto', 'producto_id', 'tipo'),
    )


class ProductoUmbralStockModel(Base):
    """
    Modelo ORM para umbrales de stock parametrizables por producto.

    Permite configurar alertas personalizadas por producto:
    - Producto A: alertar cuando stock <= 10 unidades
    - Producto B: alertar cuando stock <= 2 unidades
    - Producto C: alertar cuando stock <= 50 unidades

    Evita spam de notificaciones:
    - Solo notifica cuando se cruza el umbral (no en cada cambio)
    - Guarda timestamp de última notificación
    """
    __tablename__ = "producto_umbrales_stock"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
        comment="Un producto solo puede tener un umbral configurado"
    )

    # Umbrales de stock
    umbral_minimo: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Stock mínimo antes de notificar (warning) - Ej: 10 unidades"
    )
    umbral_critico: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Stock crítico que requiere acción inmediata - Ej: 2 unidades"
    )

    # Configuración de notificaciones
    notificar_al_llegar: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Si se debe generar notificación al alcanzar el umbral"
    )
    ultima_notificacion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        comment="Última vez que se generó una notificación para este producto"
    )

    # Control de activación
    activo: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        comment="Si el monitoreo está activo para este producto"
    )

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=True
    )

    # Relaciones
    producto = relationship("ProductoModel", foreign_keys=[producto_id])

    # Constraints e índices
    __table_args__ = (
        # Constraint: el umbral crítico debe ser menor que el mínimo
        CheckConstraint(
            'umbral_critico < umbral_minimo',
            name='check_umbral_critico_menor'
        ),
        # Constraint: umbrales deben ser positivos
        CheckConstraint(
            'umbral_minimo > 0 AND umbral_critico >= 0',
            name='check_umbrales_positivos'
        ),
        # Índices para consultas frecuentes
        sa.Index('ix_umbral_stock_activo', 'activo'),
        sa.Index('ix_umbral_stock_producto_activo', 'producto_id', 'activo'),
    )


# ========================
# DEVOLUCIONES
# ========================

class EstadoDevolucionEnum(str, Enum):
    CREADO = "creado"
    VALIDADO = "validado"
    AUTORIZADO = "autorizado"
    APROBADO = "aprobado"
    RECHAZADO = "rechazado"
    COMPLETADO = "completado"


class MotivoDevolucionEnum(str, Enum):
    PRODUCTO_DEFECTUOSO = "producto_defectuoso"
    TALLA_INCORRECTA = "talla_incorrecta"
    COLOR_INCORRECTO = "color_incorrecto"
    NO_ES_LO_ESPERADO = "no_es_lo_esperado"
    LLEGO_DANIADO = "llego_daniado"
    ENVIO_INCORRECTO = "envio_incorrecto"
    CAMBIO_DE_OPINION = "cambio_de_opinion"
    DUPLICADO = "duplicado"
    OTRO = "otro"


class EstadoProductoDevueltoEnum(str, Enum):
    NUEVO = "nuevo"
    EXCELENTE = "excelente"
    BUENO = "bueno"
    REGULAR = "regular"
    MALO = "malo"
    DANIADO = "daniado"


class MetodoReembolsoEnum(str, Enum):
    EFECTIVO = "efectivo"
    CREDITO_TIENDA = "credito_tienda"
    TRANSFERENCIA_BANCARIA = "transferencia_bancaria"
    TARJETA_CREDITO = "tarjeta_credito"
    CAMBIO_PRODUCTO = "cambio_producto"


class DevolucionModel(Base):
    """
    Modelo ORM para el encabezado de devoluciones.

    Representa una devolución de productos con control de estados,
    validaciones y procesamiento de inventario y reembolsos.
    """
    __tablename__ = "devoluciones"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    numero_devolucion: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
        comment="Formato DEV-YYYYMM0000000001"
    )
    venta_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("ventas.id"),
        nullable=False,
        index=True,
        comment="Venta original"
    )
    cliente_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("clientes.id"),
        nullable=False,
        index=True
    )
    usuario_registra_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
        comment="Usuario que registra la devolución"
    )
    sucursal_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("branches.id"),
        nullable=False,
        index=True
    )
    fecha_devolucion: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True,
        default=func.now()
    )

    # Campos de configuración
    estado: Mapped[EstadoDevolucionEnum] = mapped_column(
        SQLEnum(EstadoDevolucionEnum),
        default=EstadoDevolucionEnum.CREADO,
        nullable=False,
        index=True
    )
    motivo_devolucion: Mapped[MotivoDevolucionEnum] = mapped_column(
        SQLEnum(MotivoDevolucionEnum),
        default=MotivoDevolucionEnum.OTRO,
        nullable=False,
        index=True
    )
    metodo_reembolso: Mapped[MetodoReembolsoEnum] = mapped_column(
        SQLEnum(MetodoReembolsoEnum),
        default=MetodoReembolsoEnum.EFECTIVO,
        nullable=False,
        index=True
    )

    # Campos calculados automáticamente
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )
    total_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False,
        index=True
    )

    # Campos adicionales
    descripcion_motivo: Mapped[str] = mapped_column(
        Text,
        nullable=True,
        comment="Descripción detallada del motivo"
    )
    observaciones: Mapped[str] = mapped_column(
        Text,
        nullable=True
    )
    evidencias_urls: Mapped[str] = mapped_column(
        JSON,
        nullable=True,
        comment="URLs de evidencias en MinIO (JSON array)"
    )

    # Campos de control de procesamiento
    procesado_inventario: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Si ya se incrementó stock"
    )
    procesado_reembolso: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        comment="Si ya se procesó el reembolso"
    )

    # Auditoría
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        nullable=False,
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=func.now(),
        onupdate=func.now(),
        nullable=True
    )
    created_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    updated_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=True,
        default=None
    )
    deleted_by: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        default=None
    )

    # Relaciones
    venta = relationship("VentaModel", foreign_keys=[venta_id])
    cliente = relationship("ClienteModel", foreign_keys=[cliente_id])
    usuario_registra = relationship("UserModel", foreign_keys=[usuario_registra_id])
    sucursal = relationship("BranchModel", foreign_keys=[sucursal_id])
    detalles = relationship(
        "DetalleDevolucionModel",
        back_populates="devolucion",
        cascade="all, delete-orphan",
        lazy="selectin"
    )

    # Constraints e índices
    __table_args__ = (
        # Índices compuestos para consultas frecuentes
        sa.Index('ix_devolucion_estado_sucursal', 'estado', 'sucursal_id'),
        sa.Index('ix_devolucion_fecha_estado', 'fecha_devolucion', 'estado'),
        sa.Index('ix_devolucion_cliente_estado', 'cliente_id', 'estado'),
        sa.Index('ix_devolucion_venta', 'venta_id'),
    )


class DetalleDevolucionModel(Base):
    """
    Modelo ORM para el detalle/items de devoluciones.

    Representa cada producto devuelto con sus cantidades, precios
    y estado del producto devuelto.
    """
    __tablename__ = "detalle_devoluciones"

    # Campos principales
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    devolucion_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("devoluciones.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    venta_detalle_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("detalle_ventas.id"),
        nullable=False,
        index=True,
        comment="Referencia al detalle de venta original"
    )
    producto_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("productos.id"),
        nullable=False,
        index=True
    )
    descripcion_producto: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    cantidad: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        comment="Cantidad devuelta"
    )
    precio_unitario: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        comment="Precio al que se vendió originalmente"
    )
    porcentaje_descuento: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    porcentaje_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        default=Decimal('12.00'),
        nullable=False
    )

    # Campos calculados
    valor_descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    subtotal_antes_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    valor_impuesto: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )
    subtotal_item: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal('0.00'),
        nullable=False
    )

    # Monto de reembolso ajustado manualmente (opcional)
    monto_reembolso_ajustado: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        default=None,
        comment="Monto de reembolso ajustado manualmente. Si es NULL, se calcula automáticamente"
    )

    # Estado del producto devuelto
    estado_producto: Mapped[EstadoProductoDevueltoEnum] = mapped_column(
        SQLEnum(EstadoProductoDevueltoEnum),
        default=EstadoProductoDevueltoEnum.BUENO,
        nullable=False,
        index=True,
        comment="Estado físico del producto devuelto"
    )

    # Relaciones
    devolucion = relationship("DevolucionModel", back_populates="detalles")
    producto = relationship("ProductoModel", foreign_keys=[producto_id])
    venta_detalle = relationship("DetalleVentaModel", foreign_keys=[venta_detalle_id])

    # Constraints e índices
    __table_args__ = (
        # Constraint: cantidad debe ser positiva
        CheckConstraint(
            'cantidad > 0',
            name='check_devolucion_cantidad_positiva'
        ),
        # Constraint: precio no puede ser negativo
        CheckConstraint(
            'precio_unitario >= 0',
            name='check_devolucion_precio_no_negativo'
        ),
        # Índices para consultas frecuentes
        sa.Index('ix_detalle_devolucion_producto', 'producto_id'),
        sa.Index('ix_detalle_devolucion_venta_detalle', 'venta_detalle_id'),
    )
