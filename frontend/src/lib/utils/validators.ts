/**
 * Utility functions for validation and text processing
 */

/**
 * Converts a string to a URL-friendly slug
 */
export function slugify(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .normalize('NFD') // Decompose accented characters
    .replace(/[\u0300-\u036f]/g, '') // Remove diacritics
    .replace(/[^a-z0-9\s-]/g, '') // Keep only alphanumeric, spaces, and hyphens
    .replace(/[\s_]+/g, '-') // Replace spaces and underscores with hyphens
    .replace(/-+/g, '-') // Replace multiple hyphens with single hyphen
    .replace(/^-|-$/g, ''); // Remove leading/trailing hyphens
}

/**
 * Trims whitespace and collapses multiple spaces into single space
 */
export function trimAndCollapseSpaces(value: string): string {
  return value
    .trim()
    .replace(/\s+/g, ' '); // Replace multiple spaces with single space
}

/**
 * Validates if a number is a positive integer
 */
export function isPositiveInt(n: number): boolean {
  return Number.isInteger(n) && n > 0;
}

/**
 * Debounces a function call
 */
export function debounce<T extends (...args: any[]) => any>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout;
  return (...args: Parameters<T>) => {
    clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
}

/**
 * Validates email format
 */
export function isValidEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return emailRegex.test(email);
}

/**
 * Validates slug format (URL-friendly string)
 */
export function isValidSlug(slug: string): boolean {
  const slugRegex = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  return slugRegex.test(slug);
}

/**
 * Generates a random slug suffix to avoid conflicts
 */
export function generateRandomSuffix(): string {
  return Math.random().toString(36).substr(2, 5);
}

/**
 * Creates a unique slug by adding a suffix if needed
 */
export function createUniqueSlug(baseSlug: string, existingSlugs: string[]): string {
  let slug = slugify(baseSlug);
  
  if (!existingSlugs.includes(slug)) {
    return slug;
  }
  
  let counter = 1;
  let newSlug = `${slug}-${counter}`;
  
  while (existingSlugs.includes(newSlug)) {
    counter++;
    newSlug = `${slug}-${counter}`;
  }
  
  return newSlug;
}

/**
 * Cliente-specific validations
 */
export function validateClienteFields(formData: any): Record<string, string> {
  const errors: Record<string, string> = {};

  // Nombres validation
  if (!formData.nombres?.trim()) {
    errors.nombres = 'Los nombres son obligatorios';
  } else if (formData.nombres.trim().length < 2) {
    errors.nombres = 'Los nombres deben tener al menos 2 caracteres';
  }

  // Apellidos validation
  if (!formData.apellidos?.trim()) {
    errors.apellidos = 'Los apellidos son obligatorios';
  } else if (formData.apellidos.trim().length < 2) {
    errors.apellidos = 'Los apellidos deben tener al menos 2 caracteres';
  }

  // Email validation (optional)
  if (formData.email && !isValidEmail(formData.email)) {
    errors.email = 'El formato del email no es válido';
  }

  // Telefono validation (required, Guatemala format)
  if (!formData.telefono?.trim()) {
    errors.telefono = 'El teléfono es obligatorio';
  } else {
    const phonePatterns = [
      /^\+?502[-\s]?\d{8}$/, // +502########, 502########
      /^\d{8}$/               // ########
    ];
    const cleanPhone = formData.telefono.replace(/\s/g, '').replace(/-/g, '');
    if (!phonePatterns.some(pattern => pattern.test(cleanPhone))) {
      errors.telefono = 'Formato de teléfono inválido para Guatemala. Use +502########, 502######## o ########';
    }
  }

  // DPI validation (optional, but if provided must be 13 digits)
  if (formData.dpi && !/^\d{13}$/.test(formData.dpi)) {
    errors.dpi = 'El DPI debe tener exactamente 13 dígitos';
  }

  // Fecha nacimiento validation (optional, but must be in the past)
  if (formData.fecha_nacimiento) {
    const today = new Date();
    const birthDate = new Date(formData.fecha_nacimiento);
    if (birthDate > today) {
      errors.fecha_nacimiento = 'La fecha de nacimiento no puede ser futura';
    }
    
    // Calculate age for credit validation
    const age = today.getFullYear() - birthDate.getFullYear();
    const monthDiff = today.getMonth() - birthDate.getMonth();
    const finalAge = monthDiff < 0 || (monthDiff === 0 && today.getDate() < birthDate.getDate()) ? age - 1 : age;
    
    if (formData.tiene_credito && finalAge < 18) {
      errors.fecha_nacimiento = 'Para tener crédito debe ser mayor de edad (18 años)';
    }
  }

  // Credit validation
  if (formData.tiene_credito) {
    if (!formData.limite_credito || formData.limite_credito <= 0) {
      errors.limite_credito = 'Si tiene crédito, el límite debe ser mayor a 0';
    }
    
    if (!formData.plazo_max_meses || formData.plazo_max_meses < 3 || formData.plazo_max_meses > 18) {
      errors.plazo_max_meses = 'El plazo máximo debe estar entre 3 y 18 meses';
    }
  }

  // Lista negra vs credit validation
  if (formData.lista_negra && formData.tiene_credito) {
    errors.lista_negra = 'Un cliente en lista negra no puede tener crédito';
  }

  // Status vs credit validation
  if (!formData.is_status && formData.tiene_credito) {
    errors.is_status = 'Un cliente inactivo no puede tener crédito';
  }

  return errors;
}

/**
 * Validation rules for tipo/clase forms
 */
export const validationRules = {
  nombre: {
    minLength: 3,
    required: true,
    validator: (value: string): string | null => {
      const trimmed = trimAndCollapseSpaces(value);
      if (!trimmed) return 'El nombre es obligatorio';
      if (trimmed.length < 3) return 'El nombre debe tener al menos 3 caracteres';
      return null;
    }
  },
  
  slug: {
    required: false,
    validator: (value: string): string | null => {
      if (!value) return null; // Optional field
      if (!isValidSlug(value)) return 'El slug debe contener solo letras minúsculas, números y guiones';
      return null;
    }
  },
  
  id_tipo: {
    required: true,
    validator: (value: number): string | null => {
      if (!isPositiveInt(value)) return 'El ID debe ser un número positivo';
      return null;
    }
  },
  
  id_clase: {
    required: true,
    validator: (value: number): string | null => {
      if (!isPositiveInt(value)) return 'El ID debe ser un número positivo';
      return null;
    }
  },
  
  tipo_id: {
    required: true,
    validator: (value: number): string | null => {
      if (!isPositiveInt(value)) return 'Debe seleccionar un tipo válido';
      return null;
    }
  },
  
  orden: {
    required: false,
    validator: (value: number): string | null => {
      if (value < 0) return 'El orden no puede ser negativo';
      return null;
    }
  }
};