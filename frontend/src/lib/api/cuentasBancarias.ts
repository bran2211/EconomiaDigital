import Cookies from 'js-cookie';

import { API_BASE_URL } from '../../config/env';

export interface CuentaBancaria {
  id: number;
  banco: string;
  numero_cuenta: string;
  tipo: 'monetaria' | 'ahorro' | 'cheques';
  titular: string;
  moneda: 'GTQ' | 'USD';
  sucursal_id?: number;
  saldo_actual: string; // Decimal as string to avoid precision loss
  activa: boolean;
  observaciones?: string;
  created_at: string;
  updated_at?: string;
  created_by?: number;
  updated_by?: number;
  deleted_at?: string;
  deleted_by?: number;
}

export interface CuentaBancariaCreate {
  banco: string;
  numero_cuenta: string;
  tipo: 'monetaria' | 'ahorro' | 'cheques';
  titular: string;
  moneda?: 'GTQ' | 'USD';
  sucursal_id?: number;
  observaciones?: string;
}

export interface CuentaBancariaUpdate {
  banco?: string;
  numero_cuenta?: string;
  tipo?: 'monetaria' | 'ahorro' | 'cheques';
  titular?: string;
  moneda?: 'GTQ' | 'USD';
  sucursal_id?: number;
  observaciones?: string;
}

export interface MovimientoCuentaRequest {
  tipo: 'deposito' | 'retiro' | 'transferencia_interna' | 'cargo' | 'abono' | 'ajuste';
  monto: string;
  descripcion: string;
  fecha_valor: string; // YYYY-MM-DD
  referencia?: string;
  cuenta_destino_id?: number; // For internal transfers
}

export interface MovimientoCuenta {
  id: number;
  cuenta_id: number;
  tipo: 'deposito' | 'retiro' | 'transferencia_interna' | 'cargo' | 'abono' | 'ajuste';
  monto: string;
  descripcion: string;
  fecha_valor: string;
  usuario_id: number;
  referencia?: string;
  cuenta_destino_id?: number;
  created_at: string;
  updated_at?: string;
  created_by?: number;
  updated_by?: number;
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CuentaBancariaPaginatedResponse {
  cuentas: CuentaBancaria[];
  pagination: PaginationInfo;
}

export interface MovimientoCuentaPaginatedResponse {
  movimientos: MovimientoCuenta[];
  pagination: PaginationInfo;
}

export interface CuentaBancariaStatusResponse {
  success: boolean;
  message: string;
}

export interface CuentaBancariaListParams {
  page?: number;
  limit?: number;
  search?: string;
  banco?: string;
  tipo?: 'monetaria' | 'ahorro' | 'cheques';
  moneda?: 'GTQ' | 'USD';
  sucursal_id?: number;
  activa?: boolean;
  is_corporate?: boolean;
  include_deleted?: boolean;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

export interface MovimientoCuentaListParams {
  page?: number;
  limit?: number;
  search?: string;
  cuenta_id?: number;
  banco?: string;
  sucursal_id?: number;
  tipo?: 'deposito' | 'retiro' | 'transferencia_interna' | 'cargo' | 'abono' | 'ajuste';
  usuario_id?: number;
  fecha_desde?: string;
  fecha_hasta?: string;
  monto_min?: string;
  monto_max?: string;
  referencia?: string;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

export interface CuentaBancariaResumen {
  banco?: string;
  sucursal_id?: number;
  sucursal_nombre?: string;
  total_cuentas: number;
  cuentas_activas: number;
  saldo_total_gtq: string;
  saldo_total_usd: string;
  cuentas_por_tipo: Record<string, number>;
}

export interface CuentaBancariaEstado {
  cuenta: CuentaBancaria;
  saldo_actual: string;
  ultimos_movimientos: MovimientoCuenta[];
}

class CuentasBancariasAPI {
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

  // Get paginated cuentas bancarias
  async getCuentas(params?: CuentaBancariaListParams): Promise<CuentaBancariaPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.banco) searchParams.set('banco', params.banco);
    if (params?.tipo) searchParams.set('tipo', params.tipo);
    if (params?.moneda) searchParams.set('moneda', params.moneda);
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.activa !== undefined) searchParams.set('activa', params.activa.toString());
    if (params?.is_corporate !== undefined) searchParams.set('is_corporate', params.is_corporate.toString());
    if (params?.include_deleted) searchParams.set('include_deleted', params.include_deleted.toString());
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order_direction) searchParams.set('order_direction', params.order_direction);

    const query = searchParams.toString();
    return await this.request<CuentaBancariaPaginatedResponse>(`/cuentas-bancarias/${query ? `?${query}` : ''}`);
  }

  // Get cuenta bancaria by ID
  async getCuenta(id: number): Promise<CuentaBancaria> {
    return await this.request<CuentaBancaria>(`/cuentas-bancarias/${id}`);
  }

  // Create cuenta bancaria
  async createCuenta(cuentaData: CuentaBancariaCreate): Promise<CuentaBancaria> {
    return await this.request<CuentaBancaria>('/cuentas-bancarias/', {
      method: 'POST',
      body: JSON.stringify(cuentaData),
    });
  }

  // Update cuenta bancaria
  async updateCuenta(id: number, cuentaData: CuentaBancariaUpdate): Promise<CuentaBancaria> {
    return await this.request<CuentaBancaria>(`/cuentas-bancarias/${id}`, {
      method: 'PUT',
      body: JSON.stringify(cuentaData),
    });
  }

  // Soft delete cuenta bancaria
  async deleteCuenta(id: number, deletedBy: number): Promise<CuentaBancariaStatusResponse> {
    return await this.request<CuentaBancariaStatusResponse>(`/cuentas-bancarias/${id}?deleted_by=${deletedBy}`, {
      method: 'DELETE',
    });
  }

  // Restore cuenta bancaria
  async restoreCuenta(id: number): Promise<CuentaBancariaStatusResponse> {
    return await this.request<CuentaBancariaStatusResponse>(`/cuentas-bancarias/${id}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate cuenta bancaria
  async activateCuenta(id: number): Promise<CuentaBancariaStatusResponse> {
    return await this.request<CuentaBancariaStatusResponse>(`/cuentas-bancarias/${id}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate cuenta bancaria
  async deactivateCuenta(id: number): Promise<CuentaBancariaStatusResponse> {
    return await this.request<CuentaBancariaStatusResponse>(`/cuentas-bancarias/${id}/deactivate`, {
      method: 'PATCH',
    });
  }

  // Registrar movimiento
  async registrarMovimiento(id: number, movimientoData: MovimientoCuentaRequest): Promise<CuentaBancariaStatusResponse> {
    return await this.request<CuentaBancariaStatusResponse>(`/cuentas-bancarias/${id}/movimientos`, {
      method: 'POST',
      body: JSON.stringify(movimientoData),
    });
  }

  // Get movimientos de cuenta
  async getMovimientos(params?: MovimientoCuentaListParams): Promise<MovimientoCuentaPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.cuenta_id) searchParams.set('cuenta_id', params.cuenta_id.toString());
    if (params?.banco) searchParams.set('banco', params.banco);
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.tipo) searchParams.set('tipo', params.tipo);
    if (params?.usuario_id) searchParams.set('usuario_id', params.usuario_id.toString());
    if (params?.fecha_desde) searchParams.set('fecha_desde', params.fecha_desde);
    if (params?.fecha_hasta) searchParams.set('fecha_hasta', params.fecha_hasta);
    if (params?.monto_min) searchParams.set('monto_min', params.monto_min);
    if (params?.monto_max) searchParams.set('monto_max', params.monto_max);
    if (params?.referencia) searchParams.set('referencia', params.referencia);
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order_direction) searchParams.set('order_direction', params.order_direction);

    const query = searchParams.toString();
    return await this.request<MovimientoCuentaPaginatedResponse>(`/movimientos-cuenta/${query ? `?${query}` : ''}`);
  }

  // Get estado de cuenta
  async getEstadoCuenta(id: number, nMovimientos: number = 10): Promise<CuentaBancariaEstado> {
    return await this.request<CuentaBancariaEstado>(`/cuentas-bancarias/${id}/estado?n_movements=${nMovimientos}`);
  }

  // Get resumen de cuentas
  async getResumen(banco?: string, sucursalId?: number): Promise<CuentaBancariaResumen> {
    const searchParams = new URLSearchParams();
    
    if (banco) searchParams.set('banco', banco);
    if (sucursalId) searchParams.set('sucursal_id', sucursalId.toString());

    const query = searchParams.toString();
    return await this.request<CuentaBancariaResumen>(`/cuentas-bancarias/resumen${query ? `?${query}` : ''}`);
  }

  // Get distinct bancos
  async getBancos(): Promise<string[]> {
    return await this.request<string[]>('/cuentas-bancarias/bancos');
  }

  // Get deleted cuentas
  async getDeletedCuentas(params?: { page?: number; limit?: number; search?: string }): Promise<CuentaBancariaPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<CuentaBancariaPaginatedResponse>(`/cuentas-bancarias/deleted${query ? `?${query}` : ''}`);
  }
}

export const cuentasBancariasAPI = new CuentasBancariasAPI();
