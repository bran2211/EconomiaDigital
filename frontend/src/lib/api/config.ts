import { API_BASE_URL } from '../../config/env';
import Cookies from 'js-cookie';

export interface Configuracion {
  id: number;
  nombre_empresa: string;
  logo_url: string | null;
  telefono: string | null;
  correo: string | null;
  direccion: string | null;
  moneda: string;
  facebook_url: string | null;
  instagram_url: string | null;
  tiktok_url: string | null;
  terms_url: string | null;
  privacy_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConfiguracionUpdate {
  nombre_empresa?: string;
  logo_url?: string | null;
  telefono?: string | null;
  correo?: string | null;
  direccion?: string | null;
  moneda?: string;
  facebook_url?: string | null;
  instagram_url?: string | null;
  tiktok_url?: string | null;
  terms_url?: string | null;
  privacy_url?: string | null;
}

class ConfigAPI {
  private baseUrl: string;

  constructor() {
    // Usar variables de entorno de Astro para la URL base
    this.baseUrl = API_BASE_URL;
  }

  async fetchConfiguracion(): Promise<Configuracion> {
    try {
      // Use proxy endpoint to avoid CORS issues
      const response = await fetch(`${this.baseUrl}/configuraciones/`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const config = await response.json();
      return config;
    } catch (error) {
      console.error('❌ Error fetching configuracion:', error);
      // Fallback de configuración por defecto
      return this.getDefaultConfiguration();
    }
  }

  async updateConfiguracion(data: ConfiguracionUpdate): Promise<Configuracion> {
    try {
      // Get access token from cookies
      const accessToken = Cookies.get('access_token');

      // Prepare headers
      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
      };

      // Add Authorization header if token exists
      if (accessToken) {
        headers['Authorization'] = `Bearer ${accessToken}`;
      }

      // Use proxy endpoint to avoid CORS issues
      const response = await fetch(`${this.baseUrl}/configuraciones/`, {
        method: 'PATCH',
        headers,
        body: JSON.stringify(data),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const config = await response.json();
      return config;
    } catch (error) {
      console.error('❌ Error updating configuracion:', error);
      throw error;
    }
  }

  private getDefaultConfiguration(): Configuracion {
    return {
      id: 1,
      nombre_empresa: 'CompraFácil INSSA',
      logo_url: null,
      telefono: '+502 2222-3333',
      correo: 'info@comprafacil.com.gt',
      direccion: 'Guatemala, Guatemala',
      moneda: 'GTQ',
      color_primario: '#0303b5',
      color_secundario: '#f59e0b',
      facebook_url: 'https://facebook.com/comprafacil',
      instagram_url: 'https://instagram.com/comprafacil',
      tiktok_url: 'https://tiktok.com/@comprafacil',
      terms_url: null,
      privacy_url: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
  }
}

// Exportar instancia singleton
export const configAPI = new ConfigAPI();
