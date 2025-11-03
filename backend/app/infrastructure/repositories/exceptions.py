"""
Excepciones personalizadas para repositorios.
"""


class RepositoryException(Exception):
    """Excepción base para errores de repositorio"""
    pass


class EntityNotFoundException(RepositoryException):
    """Excepción cuando una entidad no es encontrada"""
    pass


class DuplicateEntityException(RepositoryException):
    """Excepción cuando se intenta crear una entidad que ya existe"""
    pass


class InvalidEntityDataException(RepositoryException):
    """Excepción cuando los datos de la entidad son inválidos"""
    pass


class DatabaseConnectionException(RepositoryException):
    """Excepción cuando hay problemas de conexión con la base de datos"""
    pass


class ConstraintViolationException(RepositoryException):
    """Excepción cuando se viola una restricción de base de datos"""
    pass


class ConcurrencyException(RepositoryException):
    """Excepción cuando hay conflictos de concurrencia"""
    pass


class ConflictException(RepositoryException):
    """Excepción cuando hay conflictos de datos"""
    pass


# Excepciones específicas para carrito
class CarritoNotFoundException(EntityNotFoundException):
    """Excepción cuando un carrito no es encontrado"""
    pass


class CarritoItemNotFoundException(EntityNotFoundException):
    """Excepción cuando un item del carrito no es encontrado"""
    pass


class ProductoNotAvailableException(RepositoryException):
    """Excepción cuando un producto no está disponible"""
    pass


class InsufficientStockException(RepositoryException):
    """Excepción cuando no hay suficiente stock"""
    pass


class CarritoExpiredException(RepositoryException):
    """Excepción cuando un carrito ha expirado"""
    pass