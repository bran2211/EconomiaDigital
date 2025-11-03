import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface ClaseCategoria {
  id_clase: number;
  tipo_id: number;
  nombre: string;
  slug: string;
  descripcion?: string | null;
  orden: number;
  is_active: boolean;
  created_at?: string;
  updated_at?: string;
  deleted_at?: string | null;
}

export interface ClaseCreate {
  id_clase: number;
  tipo_id: number;
  nombre: string;
  slug?: string;
  descripcion?: string | null;
  orden?: number;
  is_active?: boolean;
}

export interface ClaseUpdate {
  tipo_id?: number;
  nombre?: string;
  slug?: string;
  descripcion?: string | null;
  orden?: number;
  is_active?: boolean;
}

export interface ClasePaginatedResponse {
  clases: ClaseCategoria[];
  pagination: {
    page: number;
    limit: number;
    total: number;
    total_pages: number;
    has_next: boolean;
    has_prev: boolean;
  };
}

export interface ClaseListParams {
  tipo_id?: number;
  search?: string;
  is_active?: boolean;
  sort_by?: 'orden' | 'nombre' | 'created_at';
  order?: 'asc' | 'desc';
  page?: number;
  limit?: number;
}

export interface ClaseStatusResponse {
  success: boolean;
  message: string;
}

class ClasesAPI {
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

  // Get paginated clases
  async getAll(params?: ClaseListParams): Promise<ClasePaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.tipo_id) searchParams.set('tipo_id', params.tipo_id.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.is_active !== undefined) searchParams.set('is_active', params.is_active.toString());
    if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
    if (params?.order) searchParams.set('order', params.order);

    const query = searchParams.toString();
    return await this.request<ClasePaginatedResponse>(`/clases${query ? `?${query}` : ''}`);
  }

  // Get clase by ID
  async getById(id_clase: number): Promise<ClaseCategoria> {
    return await this.request<ClaseCategoria>(`/clases/${id_clase}`);
  }

  // Create clase
  async create(claseData: ClaseCreate): Promise<ClaseCategoria> {
    return await this.request<ClaseCategoria>('/clases', {
      method: 'POST',
      body: JSON.stringify(claseData),
    });
  }

  // Update clase
  async update(id_clase: number, claseData: ClaseUpdate): Promise<ClaseCategoria> {
    return await this.request<ClaseCategoria>(`/clases/${id_clase}`, {
      method: 'PUT',
      body: JSON.stringify(claseData),
    });
  }

  // Soft delete clase
  async delete(id_clase: number): Promise<ClaseStatusResponse> {
    return await this.request<ClaseStatusResponse>(`/clases/${id_clase}`, {
      method: 'DELETE',
    });
  }

  // Restore clase
  async restore(id_clase: number): Promise<ClaseStatusResponse> {
    return await this.request<ClaseStatusResponse>(`/clases/${id_clase}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate clase
  async activate(id_clase: number): Promise<ClaseStatusResponse> {
    return await this.request<ClaseStatusResponse>(`/clases/${id_clase}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate clase
  async deactivate(id_clase: number): Promise<ClaseStatusResponse> {
    return await this.request<ClaseStatusResponse>(`/clases/${id_clase}/deactivate`, {
      method: 'PATCH',
    });
  }
}

export const clasesAPI = new ClasesAPI();
