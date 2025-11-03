import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface Caja {
  id: number;
  codigo: string;
  nombre: string;
  sucursal_id: number;
  moneda: 'GTQ' | 'USD';
  tipo_caja: 'operativa' | 'cuenta_receptora';
  saldo_inicial: string; // Decimal as string to avoid precision loss
  saldo_actual: string;
  limite_efectivo?: string;
  estado: 'cerrada' | 'abierta' | 'arqueo_pendiente' | 'bloqueada';
  correlativo_recibo: number;
  activa: boolean;
  observaciones?: string;
  created_at: string;
  updated_at?: string;
  created_by?: number;
  updated_by?: number;
  deleted_at?: string;
  deleted_by?: number;
}

export interface CajaCreate {
  codigo: string;
  nombre: string;
  sucursal_id: number;
  moneda?: 'GTQ' | 'USD';
  tipo_caja?: 'operativa' | 'cuenta_receptora';
  saldo_inicial?: string;
  limite_efectivo?: string;
  observaciones?: string;
}

export interface CajaUpdate {
  codigo?: string;
  nombre?: string;
  moneda?: 'GTQ' | 'USD';
  tipo_caja?: 'operativa' | 'cuenta_receptora';
  limite_efectivo?: string;
  observaciones?: string;
}

export interface CajaAbrirRequest {
  monto_apertura: string;
  observaciones?: string;
}

export interface CajaCerrarRequest {
  monto_declarado: string;
  detalle_denom?: Record<string, any>;
  caja_destino_id?: number;
  observaciones?: string;
}

export interface CajaMovimientoRequest {
  tipo: 'ingreso' | 'egreso';
  monto: string;
  concepto: string;
  origen: 'venta' | 'devolucion' | 'ajuste' | 'otros';
  referencia?: string;
}

export interface CajaTransferenciaRequest {
  caja_origen_id: number;
  caja_destino_id: number;
  monto: string;
  observaciones?: string;
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CajaPaginatedResponse {
  cajas: Caja[];
  pagination: PaginationInfo;
}

export interface CajaStatusResponse {
  success: boolean;
  message: string;
}

export interface CajaListParams {
  page?: number;
  limit?: number;
  search?: string;
  sucursal_id?: number;
  estado?: 'cerrada' | 'abierta' | 'arqueo_pendiente' | 'bloqueada';
  moneda?: 'GTQ' | 'USD';
  tipo_caja?: 'operativa' | 'cuenta_receptora';
  activa?: boolean;
  include_deleted?: boolean;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

export interface CajaResumen {
  sucursal_id?: number;
  sucursal_nombre?: string;
  total_cajas: number;
  cajas_abiertas: number;
  cajas_cerradas: number;
  cajas_bloqueadas: number;
  saldo_total: string;
  fecha_desde?: string;
  fecha_hasta?: string;
}

class CajasAPI {
  private async request<T>(
    endpoint: string, 
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;
    
    const config: RequestInit = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    // Add auth header if available
    const accessToken = Cookies.get('access_token');

    if (accessToken && !config.headers) {
      config.headers = {};
    }
    if (accessToken) {
      (config.headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(url, config);
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        
        // Handle validation errors from Pydantic (422 errors)
        if (response.status === 422 && Array.isArray(errorData.detail)) {
          const validationErrors = errorData.detail
            .map((err: any) => err.msg)
            .join(', ');
          throw new Error(validationErrors);
        }
        
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      return await response.json();
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('An unexpected error occurred');
    }
  }

  // Get paginated cajas
  async getCajas(params?: CajaListParams): Promise<CajaPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.estado) searchParams.set('estado', params.estado);
    if (params?.moneda) searchParams.set('moneda', params.moneda);
    if (params?.tipo_caja) searchParams.set('tipo_caja', params.tipo_caja);
    if (params?.activa !== undefined) searchParams.set('activa', params.activa.toString());
    if (params?.include_deleted) searchParams.set('include_deleted', params.include_deleted.toString());
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order_direction) searchParams.set('order_direction', params.order_direction);

    const query = searchParams.toString();
    return await this.request<CajaPaginatedResponse>(`/cajas/${query ? `?${query}` : ''}`);
  }

  // Get caja by ID
  async getCaja(id: number): Promise<Caja> {
    return await this.request<Caja>(`/cajas/${id}`);
  }

  // Create caja
  async createCaja(cajaData: CajaCreate): Promise<Caja> {
    return await this.request<Caja>('/cajas/', {
      method: 'POST',
      body: JSON.stringify(cajaData),
    });
  }

  // Update caja
  async updateCaja(id: number, cajaData: CajaUpdate): Promise<Caja> {
    return await this.request<Caja>(`/cajas/${id}`, {
      method: 'PUT',
      body: JSON.stringify(cajaData),
    });
  }

  // Soft delete caja
  async deleteCaja(id: number, deletedBy: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}?deleted_by=${deletedBy}`, {
      method: 'DELETE',
    });
  }

  // Restore caja
  async restoreCaja(id: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate caja
  async activateCaja(id: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate caja
  async deactivateCaja(id: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/deactivate`, {
      method: 'PATCH',
    });
  }

  // Abrir caja
  async abrirCaja(id: number, abrirData: CajaAbrirRequest): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/abrir`, {
      method: 'POST',
      body: JSON.stringify(abrirData),
    });
  }

  // Cerrar caja
  async cerrarCaja(id: number, cerrarData: CajaCerrarRequest): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/cerrar`, {
      method: 'POST',
      body: JSON.stringify(cerrarData),
    });
  }

  // Registrar movimiento
  async registrarMovimiento(id: number, movimientoData: CajaMovimientoRequest): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/movimientos`, {
      method: 'POST',
      body: JSON.stringify(movimientoData),
    });
  }

  // Transferir entre cajas
  async transferir(transferenciaData: CajaTransferenciaRequest): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>('/cajas/transferencias', {
      method: 'POST',
      body: JSON.stringify(transferenciaData),
    });
  }

  // Bloquear caja
  async bloquearCaja(id: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/bloquear`, {
      method: 'PATCH',
    });
  }

  // Desbloquear caja
  async desbloquearCaja(id: number): Promise<CajaStatusResponse> {
    return await this.request<CajaStatusResponse>(`/cajas/${id}/desbloquear`, {
      method: 'PATCH',
    });
  }

  // Get resumen de cajas
  async getResumen(sucursalId?: number, fechaDesde?: string, fechaHasta?: string): Promise<CajaResumen> {
    const searchParams = new URLSearchParams();
    
    if (sucursalId) searchParams.set('sucursal_id', sucursalId.toString());
    if (fechaDesde) searchParams.set('fecha_desde', fechaDesde);
    if (fechaHasta) searchParams.set('fecha_hasta', fechaHasta);

    const query = searchParams.toString();
    return await this.request<CajaResumen>(`/cajas/resumen${query ? `?${query}` : ''}`);
  }

  // Get deleted cajas
  async getDeletedCajas(params?: { page?: number; limit?: number; search?: string }): Promise<CajaPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<CajaPaginatedResponse>(`/cajas/deleted${query ? `?${query}` : ''}`);
  }

  // Get caja asignada a usuario
  async getCajaUsuario(usuarioId: number): Promise<Caja | null> {
    return await this.request<Caja | null>(`/cajas/usuario/${usuarioId}`);
  }

  // Descargar comprobante de cierre
  async descargarComprobanteCierre(id: number, cerrarData: CajaCerrarRequest): Promise<Blob> {
    const url = `${API_BASE_URL}/cajas/${id}/cerrar/comprobante`;

    const accessToken = Cookies.get('access_token');

    const config: RequestInit = {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(cerrarData),
    };

    if (accessToken) {
      (config.headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(url, config);

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(errorText || `HTTP error! status: ${response.status}`);
      }

      return await response.blob();
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('Error al descargar comprobante');
    }
  }
}

export const cajasAPI = new CajasAPI();
