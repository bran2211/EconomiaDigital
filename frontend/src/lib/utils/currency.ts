/**
 * Utilidades para manejo de precios y moneda guatemalteca (GTQ)
 * Formatos soportados:
 * - Q2,500.00 (formato preferido)
 * - Q 2,500.00
 * - 2500.00
 * - 2.500,00 (formato europeo)
 * - 2,500.00 (formato americano)
 */

/**
 * Normaliza un valor de precio desde string a number
 * Maneja múltiples formatos de entrada y devuelve un número válido
 */
export function parsePrecio(value: string | number): number | null {
  if (typeof value === 'number') {
    return isNaN(value) ? null : value;
  }
  
  if (!value || typeof value !== 'string' || value.trim() === '') {
    return null;
  }

  // Remover espacios y símbolos de moneda
  let cleaned = value.trim().replace(/[Q\s]/g, '');
  
  // Si está vacío después de limpiar, retornar null
  if (!cleaned) return null;
  
  // Manejar diferentes formatos
  const hasComma = cleaned.includes(',');
  const hasDot = cleaned.includes('.');
  
  if (hasComma && hasDot) {
    // Formato mixto: determinar cuál es el separador decimal
    const lastCommaPos = cleaned.lastIndexOf(',');
    const lastDotPos = cleaned.lastIndexOf('.');
    
    if (lastCommaPos > lastDotPos) {
      // Formato europeo: 2.500,75
      const parts = cleaned.split(',');
      const integerPart = parts[0].replace(/\./g, ''); // eliminar separadores de miles
      const decimalPart = parts[1] || '0';
      cleaned = `${integerPart}.${decimalPart}`;
    } else {
      // Formato americano: 2,500.75
      cleaned = cleaned.replace(/,/g, ''); // eliminar separadores de miles
    }
  } else if (hasComma) {
    // Solo coma: puede ser decimal europeo (2,75) o separador de miles (2,500)
    const parts = cleaned.split(',');
    if (parts.length === 2 && parts[1].length <= 2) {
      // Probablemente decimal europeo: 2,75
      cleaned = cleaned.replace(',', '.');
    } else {
      // Probablemente separador de miles: 2,500
      cleaned = cleaned.replace(/,/g, '');
    }
  }
  
  // Validar que solo contiene dígitos y un punto decimal
  if (!/^\d+(\.\d+)?$/.test(cleaned)) {
    return null;
  }
  
  const parsed = parseFloat(cleaned);
  return isNaN(parsed) ? null : parsed;
}

/**
 * Formatea un número como precio guatemalteco
 */
export function formatPrecio(value: number | string | null): string {
  const numValue = typeof value === 'string' ? parsePrecio(value) : value;
  
  if (numValue === null || isNaN(numValue as number)) {
    return '';
  }
  
  return (numValue as number).toLocaleString('es-GT', {
    style: 'currency',
    currency: 'GTQ',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
}

/**
 * Formatea un número como precio para mostrar en inputs (sin símbolo Q)
 */
export function formatPrecioForInput(value: number | string | null): string {
  const numValue = typeof value === 'string' ? parsePrecio(value) : value;
  
  if (numValue === null || isNaN(numValue as number)) {
    return '';
  }
  
  return (numValue as number).toLocaleString('es-GT', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
}

/**
 * Valida que un precio sea válido
 */
export function validatePrecio(value: string | number): {
  isValid: boolean;
  error?: string;
  parsed?: number;
} {
  const parsed = parsePrecio(value);
  
  if (parsed === null) {
    return {
      isValid: false,
      error: 'Formato de precio inválido'
    };
  }
  
  if (parsed <= 0) {
    return {
      isValid: false,
      error: 'El precio debe ser mayor a 0'
    };
  }
  
  if (parsed > 999999999.99) {
    return {
      isValid: false,
      error: 'El precio es demasiado alto'
    };
  }
  
  return {
    isValid: true,
    parsed
  };
}

/**
 * Aplica una máscara de entrada en tiempo real para inputs de precio
 */
export function applyPriceMask(input: string, allowCurrency: boolean = false): string {
  // Permitir solo números, comas, puntos y opcionalmente Q
  const allowedChars = allowCurrency ? /[^0-9.,Q\s]/g : /[^0-9.,]/g;
  let masked = input.replace(allowedChars, '');
  
  // Limitar a un solo punto o coma decimal
  const dotCount = (masked.match(/\./g) || []).length;
  const commaCount = (masked.match(/,/g) || []).length;
  
  if (dotCount > 1) {
    // Mantener solo el primer punto
    const firstDot = masked.indexOf('.');
    masked = masked.substring(0, firstDot + 1) + masked.substring(firstDot + 1).replace(/\./g, '');
  }
  
  if (commaCount > 1) {
    // Mantener solo la primera coma
    const firstComma = masked.indexOf(',');
    masked = masked.substring(0, firstComma + 1) + masked.substring(firstComma + 1).replace(/,/g, '');
  }
  
  return masked;
}