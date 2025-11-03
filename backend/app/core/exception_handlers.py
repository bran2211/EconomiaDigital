from typing import Dict, Any

from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


# Diccionario de traducciones para mensajes de error comunes
ERROR_TRANSLATIONS = {
    "field required": "Campo requerido",
    "ensure this value has at least": "Asegúrate de que este valor tenga al menos",
    "ensure this value has at most": "Asegúrate de que este valor tenga como máximo",
    "string too short": "Texto muy corto",
    "string too long": "Texto muy largo",
    "value is not a valid email address": "El valor no es una dirección de email válida",
    "value is not a valid integer": "El valor no es un número entero válido",
    "value is not a valid float": "El valor no es un número decimal válido",
    "value could not be parsed as a boolean": "El valor no se puede interpretar como booleano",
    "Input should be a valid string": "La entrada debe ser un texto válido",
    "Input should be a valid integer": "La entrada debe ser un número entero válido",
    "Input should be a valid number": "La entrada debe ser un número válido",
    "String should have at least": "El texto debe tener al menos",
    "String should have at most": "El texto debe tener como máximo",
    "characters": "caracteres",
    "character": "caracter",
    "Value error": "Error de validación",
    "Input should be a valid email": "La entrada debe ser un email válido",
    "Input should match pattern": "La entrada debe coincidir con el patrón",
    "Missing": "Faltante",
    "Extra inputs are not permitted": "No se permiten campos adicionales",
}


def translate_error_message(error_msg: str) -> str:
    """Traduce mensajes de error de inglés a español"""
    error_msg_lower = error_msg.lower()
    
    for english_key, spanish_value in ERROR_TRANSLATIONS.items():
        if english_key.lower() in error_msg_lower:
            return error_msg.replace(english_key, spanish_value)
    
    return error_msg


def format_validation_error(error: Dict[str, Any]) -> Dict[str, str]:
    """Formatea un error de validación individual"""
    field_name = " -> ".join(str(loc) for loc in error.get("loc", []))
    error_message = translate_error_message(error.get("msg", "Error de validación"))
    
    # Personalizar mensajes para campos específicos
    field_translations = {
        "email": "correo electrónico",
        "username": "nombre de usuario",
        "password": "contraseña",
        "first_name": "nombre",
        "last_name": "apellido",
        "phone": "teléfono",
        "role": "rol",
        "is_active": "estado activo",
    }
    
    for field, translation in field_translations.items():
        if field in field_name:
            field_name = field_name.replace(field, translation)
    
    return {
        "field": field_name,
        "message": error_message
    }


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Manejador personalizado para errores de validación"""
    errors = []
    
    for error in exc.errors():
        formatted_error = format_validation_error(error)
        errors.append(formatted_error)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": errors,
            "message": "Error de validación de datos"
        }
    )