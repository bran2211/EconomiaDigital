import Cookies from 'js-cookie';
import { parsePrecio } from '../utils/currency';
import { API_BASE_URL } from '../../config/env';
import { redirectToLogin } from '../utils/auth-redirect';

export interface Producto {
  id: number;
  codigo: string;
  nombre: string;
  marca?: string | null;
  modelo?: string | null;
  precio_unitario: string | number;   // puede venir como string del backend
  saldo: number;
  is_status: boolean;
  tipo_id: number;
  clase_id: number;
  slug?: string;
  created_at?: string;
  updated_at?: string;
  deleted_at?: string | null;
  imagenes?: ProductoImagen[];
  status_label?: "ACTIVO" | "INACTIVO";

  // Campos de ofertas
  en_oferta?: boolean;
  precio_oferta?: string | number;
  descuento_porcentaje?: number;
  fecha_inicio_oferta?: string;
  fecha_fin_oferta?: string;
}

export interface ProductoImagen {
  id: number;
  url: string;
  es_principal: boolean;
  orden: number;
}

export interface ProductoCreate {
  codigo: string;
  nombre: string;
  marca?: string | null;
  modelo?: string | null;
  // acepta coma o punto; normalizar antes de enviar:
  precio_unitario: string | number;
  saldo: number;
  tipo_id: number;
  clase_id: number;
  is_status?: boolean; // default true

  // Campos de ofertas
  en_oferta?: boolean;
  precio_oferta?: string | number | null;
  descuento_porcentaje?: number | null;
  fecha_inicio_oferta?: string | null;
  fecha_fin_oferta?: string | null;
}

export interface ProductoUpdate extends Partial<Omit<ProductoCreate, "codigo">> {
  codigo?: string; // si se permite, validar duplicado
}

export interface ProductoListParams {
  page?: number; 
  limit?: number;
  order_by?: "nombre"|"codigo"|"marca"|"modelo"|"precio_unitario"|"saldo"|"created_at";
  order?: "asc"|"desc";
  search?: string;
  tipo_id?: number; 
  clase_id?: number;
  is_status?: boolean;
  precio_min?: number; 
  precio_max?: number;
  saldo_min?: number;
}

export interface PaginatedResponse<T> {
  productos?: T[];  // for products list
  items?: T[];      // generic items
  total: number;
  page: number;
  limit: number;
  pages: number;
  has_next?: boolean;
  has_prev?: boolean;
}

export interface TipoCategoria {
  id_tipo: number;
  nombre: string;
  slug: string;
  descripcion?: string;
  orden?: number;
  is_active: boolean;
}

export interface ClaseCategoria {
  id_clase: number;
  nombre: string;
  slug: string;
  descripcion?: string;
  tipo_id: number;
  orden?: number;
  is_active: boolean;
}

export interface ProductoStatusResponse {
  success?: boolean;
  message?: string;
  mensaje?: string;
  producto_id?: number;
  codigo?: string;
}

class ProductosAPI {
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
        
        // Handle 401 unauthorized
        if (response.status === 401) {
          // Clear tokens and redirect to appropriate login
          Cookies.remove('access_token');
          Cookies.remove('refresh_token');
          redirectToLogin();
          return Promise.reject(new Error('Session expired'));
        }
        
        throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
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

  /**
   * Normaliza precio usando la utilidad centralizada
   */
  private normalizePrecio(precio: string | number): number {
    const parsed = parsePrecio(precio);
    return parsed !== null ? parsed : 0;
  }

  // Get paginated productos
  async getAll(params?: ProductoListParams): Promise<PaginatedResponse<Producto>> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.tipo_id) searchParams.set('tipo_id', params.tipo_id.toString());
    if (params?.clase_id) searchParams.set('clase_id', params.clase_id.toString());
    if (params?.is_status !== undefined) searchParams.set('is_status', params.is_status.toString());
    if (params?.precio_min !== undefined) searchParams.set('precio_min', params.precio_min.toString());
    if (params?.precio_max !== undefined) searchParams.set('precio_max', params.precio_max.toString());
    if (params?.saldo_min !== undefined) searchParams.set('saldo_min', params.saldo_min.toString());
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order) searchParams.set('order', params.order);

    const query = searchParams.toString();
    const response = await this.request<PaginatedResponse<Producto>>(`/productos/?${query}`);
    
    // Ensure productos array exists and add missing pagination fields
    if (response.productos) {
      return {
        ...response,
        has_next: response.has_next ?? (response.page < response.pages),
        has_prev: response.has_prev ?? (response.page > 1)
      };
    } else if (response.items) {
      return {
        ...response,
        productos: response.items,
        has_next: response.has_next ?? (response.page < response.pages),
        has_prev: response.has_prev ?? (response.page > 1)
      };
    }
    
    // Fallback for direct array response
    return {
      productos: Array.isArray(response) ? response : [],
      total: Array.isArray(response) ? response.length : 0,
      page: 1,
      limit: 20,
      pages: 1,
      has_next: false,
      has_prev: false
    };
  }

  // Get product by ID
  async getById(id: number): Promise<Producto> {
    return await this.request<Producto>(`/productos/${id}`);
  }

  // Create product
  async create(productData: ProductoCreate): Promise<Producto> {
    // Normalize precio_unitario before sending
    const normalizedData = {
      ...productData,
      precio_unitario: this.normalizePrecio(productData.precio_unitario)
    };

    return await this.request<Producto>('/productos/', {
      method: 'POST',
      body: JSON.stringify(normalizedData),
    });
  }

  // Update product
  async update(id: number, productData: ProductoUpdate): Promise<Producto> {
    // Normalize precio_unitario if provided
    const normalizedData = { ...productData };
    if (productData.precio_unitario !== undefined) {
      normalizedData.precio_unitario = this.normalizePrecio(productData.precio_unitario);
    }

    return await this.request<Producto>(`/productos/${id}`, {
      method: 'PUT',
      body: JSON.stringify(normalizedData),
    });
  }

  // Soft delete product
  async delete(id: number): Promise<ProductoStatusResponse> {
    return await this.request<ProductoStatusResponse>(`/productos/${id}`, {
      method: 'DELETE',
    });
  }

  // Restore product
  async restore(id: number): Promise<Producto> {
    return await this.request<Producto>(`/productos/${id}/restore`, {
      method: 'POST',
    });
  }

  // Activate product
  async activate(id: number): Promise<Producto> {
    return await this.request<Producto>(`/productos/${id}/activate`, {
      method: 'POST',
    });
  }

  // Deactivate product
  async deactivate(id: number): Promise<Producto> {
    return await this.request<Producto>(`/productos/${id}/deactivate`, {
      method: 'POST',
    });
  }

  // Upload images (multipart/form-data)
  async uploadImages(id: number, files: File[]): Promise<ProductoImagen[]> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('imagenes', file);
    });

    // Remove Content-Type header to let browser set it for multipart
    return await this.request<ProductoImagen[]>(`/productos/${id}/imagenes`, {
      method: 'POST',
      headers: {
        // Don't set Content-Type for FormData
        'Authorization': Cookies.get('access_token') ? `Bearer ${Cookies.get('access_token')}` : '',
      },
      body: formData,
    });
  }

  // Set main image
  async setMainImage(id: number, imagen_id: number): Promise<Producto> {
    return await this.request<Producto>(`/productos/${id}/imagenes/${imagen_id}/principal`, {
      method: 'PATCH',
    });
  }

  // Remove image
  async removeImage(id: number, imagen_id: number): Promise<ProductoStatusResponse> {
    return await this.request<ProductoStatusResponse>(`/productos/${id}/imagenes/${imagen_id}`, {
      method: 'DELETE',
    });
  }

  // Search products
  // Search productos
  async search(query: string, limit: number = 20): Promise<Producto[]> {
    const searchParams = new URLSearchParams({
      q: query,
      limit: limit.toString()
    });

    return await this.request<Producto[]>(`/productos/search?${searchParams.toString()}`);
  }

  // Get products by type
  async getByTipo(tipo_id: number): Promise<Producto[]> {
    return await this.request<Producto[]>(`/productos/tipo/${tipo_id}`);
  }

  // Get products by class
  async getByClase(clase_id: number): Promise<Producto[]> {
    return await this.request<Producto[]>(`/productos/clase/${clase_id}`);
  }

  // Get product stats
  async getStats(): Promise<{
    total_productos: number;
    productos_activos: number;
    productos_inactivos: number;
    productos_eliminados: number;
    porcentaje_activos: number;
  }> {
    return await this.request('/productos/stats');
  }

  // === CATALOGOS ===

  // Get tipos (categories)
  async getTipos(): Promise<TipoCategoria[]> {
    const response = await this.request<{ tipos: TipoCategoria[] }>('/tipos/');
    return response.tipos || [];
  }

  // Get clases by tipo_id
  async getClases(tipo_id?: number): Promise<ClaseCategoria[]> {
    const params = new URLSearchParams();
    if (tipo_id) params.set('tipo_id', tipo_id.toString());
    params.set('limit', '100'); // Cargar hasta 100 clases para asegurar que se obtengan todas

    const query = params.toString();
    const response = await this.request<{ clases: ClaseCategoria[] }>(`/clases/?${query}`);
    return response.clases || [];
  }
}

export const productosAPI = new ProductosAPI();
