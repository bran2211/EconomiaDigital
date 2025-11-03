/**
 * Configuración centralizada de variables de entorno
 * Este archivo detecta automáticamente si estamos en el servidor (SSR) o en el cliente
 * y devuelve la URL correcta para cada caso.
 */

// Detectar si estamos en el servidor (SSR) o en el cliente
const isServer = typeof window === 'undefined';
const isDev = import.meta.env.DEV;
const isProd = import.meta.env.PROD;

// Obtener la URL base con fallback inteligente
const getApiBaseUrl = (): string => {
  // Si estamos en el servidor (SSR), usar la variable de entorno
  if (isServer) {
    return import.meta.env.PUBLIC_API_BASE_URL || 'http://localhost:8000';
  }

  // Si estamos en el cliente
  const envUrl = import.meta.env.PUBLIC_API_BASE_URL;

  // Debug logging (solo en desarrollo)
  if (isDev) {
    console.log('[ENV] Mode:', { isDev, isProd, isServer });
    console.log('[ENV] PUBLIC_API_BASE_URL from env:', envUrl);
  }

  // En producción, SIEMPRE forzar HTTPS basado en el hostname
  if (isProd) {
    const hostname = window.location.hostname;
    if (hostname === 'inssa-utatlan.shop' || hostname === 'www.inssa-utatlan.shop') {
      return 'https://api.inssa-utatlan.shop';
    }
  }

  // Si tenemos la variable de entorno Y es HTTPS, usarla
  if (envUrl) {
    // Forzar HTTPS si estamos en producción
    return isProd ? envUrl.replace('http://', 'https://') : envUrl;
  }

  // Fallback por defecto para desarrollo
  return 'http://localhost:8000';
};

const PUBLIC_API_BASE_URL = getApiBaseUrl();

/**
 * URL base del backend API
 * - En el servidor (SSR): Usa la URL completa desde variables de entorno
 * - En el cliente (desarrollo): Usa '/api' para aprovechar el proxy de Vite
 * - En el cliente (producción): Usa la URL completa del backend
 */
export const API_BASE_URL = isServer
  ? PUBLIC_API_BASE_URL
  : (isProd ? PUBLIC_API_BASE_URL : '/api');

/**
 * URL completa del backend (siempre retorna la URL completa)
 * Útil para construcción de URLs absolutas
 */
export const BACKEND_URL = PUBLIC_API_BASE_URL;

/**
 * Configuración del entorno
 */
export const ENV_CONFIG = {
  /**
   * URL base para llamadas al API
   * Usa automáticamente la URL correcta según el contexto (servidor/cliente)
   */
  apiBaseUrl: API_BASE_URL,

  /**
   * URL completa del backend
   * Siempre retorna la URL completa, sin importar el contexto
   */
  backendUrl: BACKEND_URL,

  /**
   * Indica si estamos en el servidor (SSR) o en el cliente
   */
  isServer,

  /**
   * Indica si estamos en modo desarrollo
   */
  isDevelopment: import.meta.env.DEV,

  /**
   * Indica si estamos en modo producción
   */
  isProduction: import.meta.env.PROD,
};

export default ENV_CONFIG;
