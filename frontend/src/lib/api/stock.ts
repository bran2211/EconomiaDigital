import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';
import { redirectToLogin } from '../utils/auth-redirect';

export interface StockSucursal {
  id: number;
  producto_id: number;
  branch_id: number;
  cantidad: number;
  stock_minimo?: number | null;
  stock_maximo?: number | null;
  tiene_stock_bajo: boolean;
  esta_sin_stock: boolean;
  created_at: string;
  updated_at?: string;
  // Información de la sucursal (se puede incluir via join)
  sucursal_nombre?: string;
}

export interface StockAjuste {
  cantidad: number;
  motivo?: string;
}

export interface TransferenciaStock {
  branch_id_origen: number;
  branch_id_destino: number;
  cantidad: number;
  motivo?: string;
  referencia?: string;
  observaciones?: string;
}

export interface StockResumen {
  producto_id: number;
  stock_total: number;
  sucursales_con_stock: number;
  sucursales_sin_stock: number;
  stock_por_sucursal: {
    branch_id: number;
    sucursal_nombre: string;
    cantidad: number;
    tiene_stock_bajo: boolean;
    esta_sin_stock: boolean;
  }[];
  alertas: string[];
}

class StockAPI {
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
        
        if (response.status === 422 && Array.isArray(errorData.detail)) {
          const validationErrors = errorData.detail
            .map((err: any) => err.msg)
            .join(', ');
          throw new Error(validationErrors);
        }
        
        if (response.status === 401) {
          Cookies.remove('access_token');
          Cookies.remove('refresh_token');
          redirectToLogin();
          return Promise.reject(new Error('Session expired'));
        }
        
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
      }

      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      } else {
        return {} as T;
      }
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('An unexpected error occurred');
    }
  }

  // Obtener stock de un producto en todas las sucursales
  async getStockProductoTodasSucursales(producto_id: number): Promise<StockSucursal[]> {
    return await this.request<StockSucursal[]>(`/productos/${producto_id}/stock`);
  }

  // Obtener stock de un producto en una sucursal específica
  async getStockProductoSucursal(producto_id: number, branch_id: number): Promise<StockSucursal> {
    return await this.request<StockSucursal>(`/stock/producto/${producto_id}/branch/${branch_id}`);
  }

  // Obtener stock total de un producto sumando todas las sucursales
  async getStockTotalProducto(producto_id: number): Promise<{producto_id: number, stock_total: number}> {
    return await this.request<{producto_id: number, stock_total: number}>(`/stock/producto/${producto_id}/total`);
  }

  // Obtener resumen completo de stock de un producto
  async getResumenStockProducto(producto_id: number): Promise<StockResumen> {
    return await this.request<StockResumen>(`/productos/${producto_id}/stock/resumen`);
  }

  // Ajustar stock de un producto en una sucursal
  async ajustarStock(producto_id: number, branch_id: number, ajuste: StockAjuste): Promise<StockSucursal> {
    return await this.request<StockSucursal>(`/stock/producto/${producto_id}/branch/${branch_id}/ajustar`, {
      method: 'POST',
      body: JSON.stringify({
        nueva_cantidad: ajuste.cantidad,
        motivo: ajuste.motivo || 'Ajuste de stock'
      }),
    });
  }

  // Transferir stock entre sucursales
  async transferirStock(producto_id: number, transferencia: TransferenciaStock): Promise<{
    success: boolean;
    message: string;
    transferencia_id?: number;
  }> {
    return await this.request<{
      success: boolean;
      message: string;
      transferencia_id?: number;
    }>(`/stock/transferir/${producto_id}/from/${transferencia.branch_id_origen}`, {
      method: 'POST',
      body: JSON.stringify({
        branch_destino_id: transferencia.branch_id_destino,
        cantidad: transferencia.cantidad,
        motivo: transferencia.motivo || 'Transferencia entre sucursales',
        referencia: transferencia.referencia,
        observaciones: transferencia.observaciones
      }),
    });
  }

  // Inicializar stock de un producto en una sucursal
  async inicializarStock(producto_id: number, branch_id: number, cantidad: number, motivo?: string, stock_minimo?: number, stock_maximo?: number): Promise<StockSucursal> {
    return await this.request<StockSucursal>(`/stock/inicializar`, {
      method: 'POST',
      body: JSON.stringify({
        producto_id,
        branch_id,
        cantidad,
        stock_minimo,
        stock_maximo,
        motivo: motivo || 'Inicialización de stock'
      }),
    });
  }
}

export const stockAPI = new StockAPI();
