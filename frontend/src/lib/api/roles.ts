import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface Role {
  id: number;
  name: string;
  display_name: string;
  description: string;
  is_active: boolean;
  is_system: boolean;
  permissions?: Record<string, any>;
  created_at: string;
  updated_at?: string;
}

export interface RoleCreate {
  name: string;
  display_name: string;
  description: string;
  is_active?: boolean;
  permissions?: Record<string, any>;
}

export interface RoleUpdate {
  name?: string;
  display_name?: string;
  description?: string;
  is_active?: boolean;
  permissions?: Record<string, any>;
}

export interface RoleListResponse {
  roles: Role[];
  total: number;
  page: number;
  limit: number;
}

export interface RoleCountResponse {
  total: number;
  active: number;
  inactive: number;
  system: number;
  custom: number;
}

export interface RoleStatusResponse {
  success: boolean;
  message: string;
}

export interface RoleListParams {
  page?: number;
  limit?: number;
  only_active?: boolean;
  only_system?: boolean;
  only_custom?: boolean;
}

class RolesAPI {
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

      // Handle 204 No Content responses
      if (response.status === 204) {
        return {} as T;
      }

      return await response.json();
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('An unexpected error occurred');
    }
  }

  // Get paginated roles
  async getRoles(params?: RoleListParams): Promise<RoleListResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.only_active !== undefined) searchParams.set('only_active', params.only_active.toString());
    if (params?.only_system !== undefined) searchParams.set('only_system', params.only_system.toString());
    if (params?.only_custom !== undefined) searchParams.set('only_custom', params.only_custom.toString());

    const query = searchParams.toString();
    return await this.request<RoleListResponse>(`/roles/${query ? `?${query}` : ''}`);
  }

  // Get role by ID
  async getRole(id: number): Promise<Role> {
    return await this.request<Role>(`/roles/${id}`);
  }

  // Get role count
  async getRoleCount(): Promise<RoleCountResponse> {
    return await this.request<RoleCountResponse>('/roles/count');
  }

  // Create role
  async createRole(roleData: RoleCreate): Promise<Role> {
    return await this.request<Role>('/roles/', {
      method: 'POST',
      body: JSON.stringify(roleData),
    });
  }

  // Update role
  async updateRole(id: number, roleData: RoleUpdate): Promise<Role> {
    return await this.request<Role>(`/roles/${id}`, {
      method: 'PUT',
      body: JSON.stringify(roleData),
    });
  }

  // Delete role
  async deleteRole(id: number): Promise<void> {
    return await this.request<void>(`/roles/${id}`, {
      method: 'DELETE',
    });
  }
}

export const rolesAPI = new RolesAPI();
