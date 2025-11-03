"""
Custom exceptions for the CompraFacil backend application.
"""


class BaseCustomException(Exception):
    """Base exception class for custom exceptions."""
    
    def __init__(self, message: str = "An error occurred", detail: str = None):
        self.message = message
        self.detail = detail
        super().__init__(self.message)


class ValidationException(BaseCustomException):
    """Raised when validation fails."""
    
    def __init__(self, message: str = "Validation error", detail: str = None):
        super().__init__(message, detail)


class NotFoundException(BaseCustomException):
    """Raised when a resource is not found."""
    
    def __init__(self, message: str = "Resource not found", detail: str = None):
        super().__init__(message, detail)


class ConflictException(BaseCustomException):
    """Raised when there's a conflict with the current state."""
    
    def __init__(self, message: str = "Conflict error", detail: str = None):
        super().__init__(message, detail)


class AuthenticationException(BaseCustomException):
    """Raised when authentication fails."""
    
    def __init__(self, message: str = "Authentication failed", detail: str = None):
        super().__init__(message, detail)


class AuthorizationException(BaseCustomException):
    """Raised when authorization fails."""
    
    def __init__(self, message: str = "Authorization failed", detail: str = None):
        super().__init__(message, detail)


class BusinessRuleException(BaseCustomException):
    """Raised when a business rule is violated."""
    
    def __init__(self, message: str = "Business rule violation", detail: str = None):
        super().__init__(message, detail)


class InsufficientStockException(BaseCustomException):
    """Raised when there's insufficient stock for an operation."""
    
    def __init__(self, message: str = "Insufficient stock", detail: str = None):
        super().__init__(message, detail)


class DatabaseException(BaseCustomException):
    """Raised when database operations fail."""
    
    def __init__(self, message: str = "Database error", detail: str = None):
        super().__init__(message, detail)