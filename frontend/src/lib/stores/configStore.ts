import { writable } from 'svelte/store';
import type { Configuracion } from '../api/config';
import { configAPI } from '../api/config';

// Estado inicial de la configuración
const initialConfig: Configuracion | null = null;

// Store principal para la configuración
export const configStore = writable<Configuracion | null>(initialConfig);

// Store para estado de carga
export const configLoading = writable<boolean>(false);

// Store para errores
export const configError = writable<string | null>(null);

// Función para cargar la configuración
export async function loadConfig(): Promise<void> {
  try {
    configLoading.set(true);
    configError.set(null);

    const config = await configAPI.fetchConfiguracion();

    configStore.set(config);

  } catch (error) {
    console.error('Error cargando configuración:', error);
    configError.set('Error al cargar la configuración del sistema');

    // Usar configuración por defecto en caso de error
    const defaultConfig: Configuracion = {
      id: 1,
      nombre_empresa: 'CompraFácil INSSA',
      logo_url: null,
      telefono: '+502 2222-3333',
      correo: 'info@comprafacil.com.gt',
      direccion: 'Guatemala, Guatemala',
      moneda: 'GTQ',
      facebook_url: 'https://facebook.com/comprafacil',
      instagram_url: 'https://instagram.com/comprafacil',
      tiktok_url: 'https://tiktok.com/@comprafacil',
      terms_url: null,
      privacy_url: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };

    configStore.set(defaultConfig);
  } finally {
    configLoading.set(false);
  }
}

// Función para actualizar configuración
export async function updateConfig(data: any): Promise<void> {
  try {
    configLoading.set(true);
    configError.set(null);

    const updatedConfig = await configAPI.updateConfiguracion(data);
    configStore.set(updatedConfig);

    // Disparar evento personalizado para notificar éxito
    if (typeof document !== 'undefined') {
      document.dispatchEvent(new CustomEvent('configSaved', {
        detail: { config: updatedConfig, changes: data }
      }));
    }

  } catch (error) {
    console.error('Error actualizando configuración:', error);
    configError.set('Error al actualizar la configuración');

    // Disparar evento de error
    if (typeof document !== 'undefined') {
      document.dispatchEvent(new CustomEvent('configError', {
        detail: { error, changes: data }
      }));
    }

    throw error;
  } finally {
    configLoading.set(false);
  }
}

// Función auxiliar para obtener configuración actual de forma síncrona
export function getCurrentConfig(): Configuracion | null {
  let currentConfig: Configuracion | null = null;
  configStore.subscribe(config => {
    currentConfig = config;
  })();
  return currentConfig;
}

// Función para obtener el logo o placeholder
export function getLogoOrPlaceholder(config: Configuracion | null): string {
  if (config?.logo_url) {
    return config.logo_url;
  }

  // Generar placeholder con iniciales
  const iniciales = config?.nombre_empresa
    ?.split(' ')
    .map(word => word.charAt(0).toUpperCase())
    .join('')
    .slice(0, 2) || 'CF';

  // Retornar un SVG placeholder con las iniciales
  return `data:image/svg+xml;base64,${btoa(`
    <svg width="100" height="100" xmlns="http://www.w3.org/2000/svg">
      <rect width="100" height="100" fill="#0303b5"/>
      <text x="50" y="50" text-anchor="middle" dy="0.3em"
            font-family="Arial, sans-serif" font-size="32" font-weight="bold"
            fill="white">${iniciales}</text>
    </svg>
  `)}`;
}

// Función para formatear precios con la moneda configurada
export function formatPrice(amount: number, config: Configuracion | null): string {
  const moneda = config?.moneda || 'GTQ';

  // Mapeo básico de símbolos de moneda
  const currencySymbols: { [key: string]: string } = {
    'GTQ': 'Q',
    'USD': '$',
    'EUR': '€',
    'MXN': '$',
    'COP': '$',
    'CRC': '₡'
  };

  const symbol = currencySymbols[moneda] || moneda;

  return `${symbol}${amount.toLocaleString('es-GT', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2
  })}`;
}

