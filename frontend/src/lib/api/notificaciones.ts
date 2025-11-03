import { API_BASE_URL } from '../../config/env';
/**
 * API Client para el sistema de notificaciones
 */

export interface Notificacion {
  id: number;
  tipo: 'stock_bajo' | 'stock_critico' | 'info' | 'warning' | 'error' | 'success';
  titulo: string;
  mensaje: string;
  usuario_id: number | null;
  rol: 'admin' | 'manager' | 'sales' | null;
  leida: boolean;
  fecha_creacion: string;
  fecha_lectura: string | null;
  producto_id: number | null;
  metadata: Record<string, any> | null;
}

export interface NotificacionListResponse {
  notificaciones: Notificacion[];
  total: number;
  no_leidas: number;
}

export interface NotificacionCountResponse {
  total: number;
  no_leidas: number;
}

export class NotificacionesAPI {
  private token: string | null = null;

  constructor(token?: string) {
    this.token = token || null;
  }

  setToken(token: string) {
    this.token = token;
  }

  hasToken(): boolean {
    return !!this.token;
  }

  private getHeaders(): HeadersInit {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    };

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`;
    }

    return headers;
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;

    const response = await fetch(url, {
      ...options,
      headers: {
        ...this.getHeaders(),
        ...options.headers,
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));

      // CRÍTICO: No loguear errores 401 si no hay token (logout en progreso)
      // Esto previene spam de errores en consola durante el logout
      const is401 = response.status === 401;
      const hasNoToken = !this.token;

      if (!(is401 && hasNoToken)) {
        console.error('[NotificacionesAPI] Error:', error);
      }

      throw new Error(error.detail || `Error ${response.status}`);
    }

    return response.json();
  }

  /**
   * Obtener notificaciones del usuario actual
   */
  async getNotificaciones(
    soloNoLeidas: boolean = false,
    limit: number = 100,
    offset: number = 0
  ): Promise<NotificacionListResponse> {
    const params = new URLSearchParams({
      solo_no_leidas: soloNoLeidas.toString(),
      limit: limit.toString(),
      offset: offset.toString(),
    });

    return this.request<NotificacionListResponse>(
      `/notificaciones/?${params}`
    );
  }

  /**
   * Contar notificaciones no leídas
   */
  async countNoLeidas(): Promise<NotificacionCountResponse> {
    return this.request<NotificacionCountResponse>('/notificaciones/count');
  }

  /**
   * Marcar una notificación como leída
   */
  async marcarComoLeida(notificacionId: number): Promise<Notificacion> {
    return this.request<Notificacion>(
      `/notificaciones/${notificacionId}/leer`,
      {
        method: 'PUT',
      }
    );
  }

  /**
   * Marcar todas las notificaciones como leídas
   */
  async marcarTodasLeidas(): Promise<{ message: string; count: number }> {
    return this.request<{ message: string; count: number }>(
      '/notificaciones/leer-todas',
      {
        method: 'PUT',
      }
    );
  }

  /**
   * Eliminar una notificación
   */
  async eliminarNotificacion(notificacionId: number): Promise<{ message: string }> {
    return this.request<{ message: string }>(
      `/notificaciones/${notificacionId}`,
      {
        method: 'DELETE',
      }
    );
  }

  /**
   * Crear una notificación (solo admin)
   */
  async crearNotificacion(data: {
    tipo: string;
    titulo: string;
    mensaje: string;
    usuario_id?: number | null;
    rol?: string | null;
    producto_id?: number | null;
    metadata?: Record<string, any> | null;
  }): Promise<Notificacion> {
    return this.request<Notificacion>('/notificaciones/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }
}

// Instancia singleton
export const notificacionesAPI = new NotificacionesAPI();
