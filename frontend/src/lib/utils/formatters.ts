/**
 * Formatear precio en centavos a Quetzales
 * Backend envía precios en centavos (ej: 12500 = Q125.00)
 */
export function formatPrice(priceInCents: number): string {
  const price = priceInCents / 100;
  return new Intl.NumberFormat('es-GT', {
    style: 'currency',
    currency: 'GTQ',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(price);
}

/**
 * Formatear precio que ya viene en quetzales (no en centavos)
 * Para APIs públicas que retornan precios directos
 */
export function formatPriceQuetzales(price: number): string {
  return new Intl.NumberFormat('es-GT', {
    style: 'currency',
    currency: 'GTQ',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(price);
}

/**
 * Formatear precio simple sin símbolo de moneda
 */
export function formatPriceSimple(priceInCents: number): string {
  const price = priceInCents / 100;
  return price.toFixed(2);
}

/**
 * Formatear fecha para Guatemala
 */
export function formatDate(date: Date | string): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return new Intl.DateTimeFormat('es-GT', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  }).format(dateObj);
}

/**
 * Formatear fecha y hora
 */
export function formatDateTime(date: Date | string): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return new Intl.DateTimeFormat('es-GT', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(dateObj);
}

/**
 * Formatear número con separadores de miles
 */
export function formatNumber(num: number): string {
  return new Intl.NumberFormat('es-GT').format(num);
}

/**
 * Formatear texto para URLs (slug)
 */
export function formatSlug(text: string): string {
  return text
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '') // Remover acentos
    .replace(/[^a-z0-9\s-]/g, '') // Solo letras, números, espacios y guiones
    .trim()
    .replace(/\s+/g, '-') // Espacios a guiones
    .replace(/-+/g, '-'); // Múltiples guiones a uno solo
}

/**
 * Truncar texto con elipsis
 */
export function truncateText(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength).trim() + '...';
}

/**
 * Formatear número de teléfono guatemalteco
 * Ejemplo: 50234567 -> +502 3456-7890
 */
export function formatPhoneNumber(phone: string): string {
  // Remover espacios y caracteres especiales
  const cleaned = phone.replace(/\D/g, '');

  // Si no tiene código de país, agregar 502
  const withCountryCode = cleaned.startsWith('502') ? cleaned : `502${cleaned}`;

  // Formatear según estándar guatemalteco
  if (withCountryCode.length === 11) {
    return `+${withCountryCode.substring(0, 3)} ${withCountryCode.substring(3, 7)}-${withCountryCode.substring(7)}`;
  }

  return phone; // Retornar original si no coincide con formato esperado
}

/**
 * Formatear porcentaje de descuento
 */
export function formatDiscount(originalPrice: number, discountPrice: number): string {
  const discount = ((originalPrice - discountPrice) / originalPrice) * 100;
  return `${Math.round(discount)}% OFF`;
}

/**
 * Formatear rating con estrellas
 */
export function formatRating(rating: number, maxRating = 5): string {
  const fullStars = Math.floor(rating);
  const hasHalfStar = rating % 1 >= 0.5;
  const emptyStars = maxRating - fullStars - (hasHalfStar ? 1 : 0);

  return '★'.repeat(fullStars) +
         (hasHalfStar ? '☆' : '') +
         '☆'.repeat(emptyStars);
}

/**
 * Formatear teléfono guatemalteco específico
 */
export function formatPhoneGT(phone: string): string {
  const cleaned = phone.replace(/\D/g, '');
  if (cleaned.length === 8) {
    return `${cleaned.substring(0, 4)}-${cleaned.substring(4)}`;
  }
  return phone;
}

/**
 * Normalizar teléfono guatemalteco
 */
export function normalizePhoneGT(phone: string): string {
  return phone.replace(/\D/g, '');
}

/**
 * Normalizar NIT guatemalteco
 */
export function normalizeNIT(nit: string): string {
  return nit.replace(/\D/g, '');
}

/**
 * Formatear fecha para input HTML
 */
export function formatDateForInput(date: Date | string): string {
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return dateObj.toISOString().split('T')[0];
}