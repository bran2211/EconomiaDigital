import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface TipoCategoria {
  id_tipo: number;
  nombre: string;
  slug: string;
  descripcion?: string | null;
  orden: number;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
  deleted_at?: string | null;
}

export interface TipoCreate {
  id_tipo: number;
  nombre: string;
  slug?: string;
  descripcion?: string | null;
  orden?: number;
  is_active?: boolean;
}

export interface TipoUpdate {
  nombre?: string;
  slug?: string;
  descripcion?: string | null;
  orden?: number;
  is_active?: boolean;
}

export interface TipoPaginatedResponse {
  tipos: TipoCategoria[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
}

export interface TipoListParams {
  search?: string;
  is_active?: boolean;
  sort_by?: 'orden' | 'nombre' | 'created_at';
  order?: 'asc' | 'desc';
  page?: number;
  limit?: number;
}

export interface TipoStatusResponse {
  success: boolean;
  message: string;
}

class TiposAPI {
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
        
        // Handle conflict errors (409)
        if (response.status === 409) {
          throw new Error(errorData.detail || 'Ya existe un registro con esos datos');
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

  // Get paginated tipos
  async getAll(params?: TipoListParams): Promise<TipoPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.is_active !== undefined) searchParams.set('is_active', params.is_active.toString());
    if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
    if (params?.order) searchParams.set('order', params.order);

    const query = searchParams.toString();
    return await this.request<TipoPaginatedResponse>(`/tipos${query ? `?${query}` : ''}`);
  }

  // Get tipo by ID
  async getById(id_tipo: number): Promise<TipoCategoria> {
    return await this.request<TipoCategoria>(`/tipos/${id_tipo}`);
  }

  // Create tipo
  async create(tipoData: TipoCreate): Promise<TipoCategoria> {
    return await this.request<TipoCategoria>('/tipos', {
      method: 'POST',
      body: JSON.stringify(tipoData),
    });
  }

  // Update tipo
  async update(id_tipo: number, tipoData: TipoUpdate): Promise<TipoCategoria> {
    return await this.request<TipoCategoria>(`/tipos/${id_tipo}`, {
      method: 'PUT',
      body: JSON.stringify(tipoData),
    });
  }

  // Soft delete tipo
  async delete(id_tipo: number): Promise<TipoStatusResponse> {
    return await this.request<TipoStatusResponse>(`/tipos/${id_tipo}`, {
      method: 'DELETE',
    });
  }

  // Restore tipo
  async restore(id_tipo: number): Promise<TipoStatusResponse> {
    return await this.request<TipoStatusResponse>(`/tipos/${id_tipo}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate tipo
  async activate(id_tipo: number): Promise<TipoStatusResponse> {
    return await this.request<TipoStatusResponse>(`/tipos/${id_tipo}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate tipo
  async deactivate(id_tipo: number): Promise<TipoStatusResponse> {
    return await this.request<TipoStatusResponse>(`/tipos/${id_tipo}/deactivate`, {
      method: 'PATCH',
    });
  }
}

export const tiposAPI = new TiposAPI();
