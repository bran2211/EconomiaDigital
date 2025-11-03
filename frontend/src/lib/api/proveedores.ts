import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';
import { redirectToLogin } from '../utils/auth-redirect';

export interface ProveedorContacto {
  id?: number;
  nombre: string;
  cargo?: string;
  email?: string;
  telefono?: string;
  whatsapp: boolean;
  notas?: string;
  principal: boolean;
}

export interface ProveedorDireccion {
  id?: number;
  etiqueta: string;
  pais: string;
  departamento?: string;
  municipio?: string;
  linea1: string;
  linea2?: string;
  codigo_postal?: string;
  es_facturacion: boolean;
  es_envio: boolean;
}

export interface ProveedorBanco {
  id?: number;
  banco: string;
  tipo_cuenta: 'monetaria' | 'ahorro' | 'otro';
  numero_cuenta: string;
  titular: string;
  moneda: 'GTQ' | 'USD';
  swift?: string;
}

export interface ProveedorSucursal {
  id: number;
  sucursal_id: number;
  condiciones_especiales?: string;
  dias_visita?: string;
}

export interface Proveedor {
  id: number;
  codigo: string;
  nombre_legal: string;
  nombre_comercial?: string;
  nit: string;
  tipo_persona: 'individual' | 'juridica' | 'consumidor_final_excepcional';
  email?: string;
  telefono?: string;
  website?: string;
  categoria: 'fabricante' | 'distribuidor' | 'mayorista' | 'servicios' | 'logistica' | 'otro';
  pais: string;
  departamento?: string;
  municipio?: string;
  direccion?: string;
  observaciones?: string;
  activo: boolean;
  bloqueado: boolean;
  
  // Crédito
  credito_habilitado: boolean;
  dias_credito?: number;
  limite_credito?: number;
  saldo_actual: number;
  termino_pago: 'contado' | 'credito' | 'transferencia_anticipada';
  metodo_pago_preferido: 'efectivo' | 'transferencia' | 'tarjeta' | 'cheque';
  
  // KPIs
  rating?: number;
  on_time_pct?: number;
  defect_rate_pct?: number;
  
  // Relaciones
  contactos?: ProveedorContacto[];
  direcciones?: ProveedorDireccion[];
  bancos?: ProveedorBanco[];
  sucursales?: ProveedorSucursal[];
  
  // Timestamps
  created_at: string;
  updated_at?: string;
  deleted_at?: string;
  created_by?: number;
  updated_by?: number;
  deleted_by?: number;
}

export interface ProveedorCreate {
  codigo?: string;
  nombre_legal: string;
  nombre_comercial?: string;
  nit: string;
  tipo_persona: 'individual' | 'juridica' | 'consumidor_final_excepcional';
  email?: string;
  telefono?: string;
  website?: string;
  categoria: 'fabricante' | 'distribuidor' | 'mayorista' | 'servicios' | 'logistica' | 'otro';
  pais: string;
  departamento?: string;
  municipio?: string;
  direccion?: string;
  observaciones?: string;
  activo?: boolean;
  
  // Crédito
  credito_habilitado?: boolean;
  dias_credito?: number;
  limite_credito?: number;
  termino_pago?: 'contado' | 'credito' | 'transferencia_anticipada';
  metodo_pago_preferido?: 'efectivo' | 'transferencia' | 'tarjeta' | 'cheque';
  
  // Relaciones
  contactos?: Omit<ProveedorContacto, 'id'>[];
  direcciones?: Omit<ProveedorDireccion, 'id'>[];
  bancos?: Omit<ProveedorBanco, 'id'>[];
}

export interface ProveedorUpdate {
  nombre_legal?: string;
  nombre_comercial?: string;
  nit?: string;
  tipo_persona?: 'individual' | 'juridica' | 'consumidor_final_excepcional';
  email?: string;
  telefono?: string;
  website?: string;
  categoria?: 'fabricante' | 'distribuidor' | 'mayorista' | 'servicios' | 'logistica' | 'otro';
  pais?: string;
  departamento?: string;
  municipio?: string;
  direccion?: string;
  observaciones?: string;
  activo?: boolean;
  
  // Crédito
  credito_habilitado?: boolean;
  dias_credito?: number;
  limite_credito?: number;
  termino_pago?: 'contado' | 'credito' | 'transferencia_anticipada';
  metodo_pago_preferido?: 'efectivo' | 'transferencia' | 'tarjeta' | 'cheque';
  
  // Relaciones
  contactos?: ProveedorContacto[];
  direcciones?: ProveedorDireccion[];
  bancos?: ProveedorBanco[];
}

export interface ProveedorListParams {
  page?: number;
  limit?: number;
  search?: string;
  activo?: boolean;
  bloqueado?: boolean;
  categoria?: string;
  termino_pago?: string;
  credito_habilitado?: boolean;
  sucursal_id?: number;
  pais?: string;
  departamento?: string;
  dias_credito_min?: number;
  dias_credito_max?: number;
  limite_credito_min?: number;
  limite_credito_max?: number;
  rating_min?: number;
  rating_max?: number;
  on_time_pct_min?: number;
  on_time_pct_max?: number;
  order_by?: 'nombre_legal' | 'codigo' | 'created_at' | 'rating' | 'saldo_actual' | 'on_time_pct';
  order?: 'asc' | 'desc';
}

export interface ProveedorEstadoCuenta {
  proveedor_id: number;
  saldo_actual: number;
  limite_credito: number;
  credito_disponible: number;
  facturas_abiertas: number;
  dias_atraso_promedio: number;
  promedio_dias_pago: number;
  facturas_vencidas: Array<{
    numero: string;
    fecha_vencimiento: string;
    monto: number;
    dias_vencida: number;
  }>;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface LinkSucursalData {
  condiciones_especiales?: string;
  dias_visita?: string;
}

class ProveedoresAPI {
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

    // Add auth header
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
            .map((err: any) => `${err.loc?.join('.')}: ${err.msg}`)
            .join(', ');
          throw new Error(validationErrors);
        }
        
        // Handle 401 unauthorized
        if (response.status === 401) {
          Cookies.remove('access_token');
          Cookies.remove('refresh_token');
          redirectToLogin();
          return Promise.reject(new Error('Session expired'));
        }
        
        throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
      }

      // Handle empty responses (for DELETE endpoints)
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

  // Generate unique provider code
  generateCodigo(): string {
    const now = new Date();
    const year = now.getFullYear();
    const month = (now.getMonth() + 1).toString().padStart(2, '0');
    const random = Math.floor(Math.random() * 9999).toString().padStart(4, '0');
    return `PROV-${year}${month}-${random}`;
  }

  // Get paginated providers
  async getAll(params?: ProveedorListParams): Promise<PaginatedResponse<Proveedor>> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.activo !== undefined) searchParams.set('activo', params.activo.toString());
    if (params?.bloqueado !== undefined) searchParams.set('bloqueado', params.bloqueado.toString());
    if (params?.categoria) searchParams.set('categoria', params.categoria);
    if (params?.termino_pago) searchParams.set('termino_pago', params.termino_pago);
    if (params?.credito_habilitado !== undefined) searchParams.set('credito_habilitado', params.credito_habilitado.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.pais) searchParams.set('pais', params.pais);
    if (params?.departamento) searchParams.set('departamento', params.departamento);
    if (params?.dias_credito_min !== undefined) searchParams.set('dias_credito_min', params.dias_credito_min.toString());
    if (params?.dias_credito_max !== undefined) searchParams.set('dias_credito_max', params.dias_credito_max.toString());
    if (params?.limite_credito_min !== undefined) searchParams.set('limite_credito_min', params.limite_credito_min.toString());
    if (params?.limite_credito_max !== undefined) searchParams.set('limite_credito_max', params.limite_credito_max.toString());
    if (params?.rating_min !== undefined) searchParams.set('rating_min', params.rating_min.toString());
    if (params?.rating_max !== undefined) searchParams.set('rating_max', params.rating_max.toString());
    if (params?.on_time_pct_min !== undefined) searchParams.set('on_time_pct_min', params.on_time_pct_min.toString());
    if (params?.on_time_pct_max !== undefined) searchParams.set('on_time_pct_max', params.on_time_pct_max.toString());
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order) searchParams.set('order', params.order);

    const query = searchParams.toString();
    const response = await this.request<any>(`/proveedores/?${query}`);
    
    // Handle different response formats from backend
    if (response.proveedores) {
      return {
        items: response.proveedores,
        total: response.total,
        page: response.page,
        limit: response.limit,
        total_pages: response.total_pages,
        has_next: response.has_next,
        has_prev: response.has_prev
      };
    } else if (response.items) {
      return response;
    }
    
    // Fallback for direct array response
    return {
      items: Array.isArray(response) ? response : [],
      total: Array.isArray(response) ? response.length : 0,
      page: 1,
      limit: 20,
      total_pages: 1,
      has_next: false,
      has_prev: false
    };
  }

  // Get provider by ID
  async getById(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}`);
  }

  // Create provider
  async create(proveedorData: ProveedorCreate): Promise<Proveedor> {
    return await this.request<Proveedor>('/proveedores/', {
      method: 'POST',
      body: JSON.stringify(proveedorData),
    });
  }

  // Update provider
  async update(id: number, proveedorData: ProveedorUpdate): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}`, {
      method: 'PUT',
      body: JSON.stringify(proveedorData),
    });
  }

  // Soft delete provider
  async delete(id: number): Promise<void> {
    await this.request(`/proveedores/${id}`, {
      method: 'DELETE',
    });
  }

  // Restore provider
  async restore(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate provider
  async activate(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate provider
  async deactivate(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}/deactivate`, {
      method: 'PATCH',
    });
  }

  // Block provider
  async block(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}/block`, {
      method: 'PATCH',
    });
  }

  // Unblock provider
  async unblock(id: number): Promise<Proveedor> {
    return await this.request<Proveedor>(`/proveedores/${id}/unblock`, {
      method: 'PATCH',
    });
  }

  // Get provider account status
  async getEstadoCuenta(id: number): Promise<ProveedorEstadoCuenta> {
    return await this.request<ProveedorEstadoCuenta>(`/proveedores/${id}/estado-cuenta`);
  }

  // Link provider to branch
  async linkSucursal(id: number, sucursalId: number, data: LinkSucursalData): Promise<void> {
    await this.request(`/proveedores/${id}/sucursales/${sucursalId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Unlink provider from branch
  async unlinkSucursal(id: number, sucursalId: number): Promise<void> {
    await this.request(`/proveedores/${id}/sucursales/${sucursalId}`, {
      method: 'DELETE',
    });
  }

  // Search providers
  async search(query: string, limit: number = 20): Promise<Proveedor[]> {
    const searchParams = new URLSearchParams({
      search: query,
      limit: limit.toString()
    });
    
    const response = await this.request<PaginatedResponse<Proveedor>>(`/proveedores/search?${searchParams.toString()}`);
    return response.items || [];
  }

  // Validate NIT Guatemala
  validateNIT(nit: string): boolean {
    const nitRegex = /^\d{7,8}-[0-9Kk]$/;
    return nitRegex.test(nit) || nit === 'CF';
  }

  // Validate Guatemala phone
  validatePhone(phone: string): boolean {
    const phoneRegex = /^\+?502[ -]?\d{4}[ -]?\d{4}$/;
    return phoneRegex.test(phone);
  }

  // Format currency for display
  formatCurrency(amount: number): string {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ'
    }).format(amount);
  }
}

export const proveedoresAPI = new ProveedoresAPI();
