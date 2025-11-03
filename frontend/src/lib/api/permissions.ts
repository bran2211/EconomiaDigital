import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface Permission {
  id: number;
  name: string;
  display_name: string;
  description: string;
  resource: string;
  action: string;
  is_active: boolean;
  category?: string;
  created_at: string;
  updated_at?: string;
}

export interface PermissionCreate {
  display_name: string;
  description: string;
  resource: string;
  action: string;
  is_active?: boolean;
  category?: string;
}

export interface PermissionUpdate {
  display_name?: string;
  description?: string;
  resource?: string;
  action?: string;
  is_active?: boolean;
  category?: string;
}

export interface PermissionListResponse {
  permissions: Permission[];
  total: number;
  page: number;
  limit: number;
}

export interface PermissionCountResponse {
  total: number;
  active: number;
  inactive: number;
}

export interface PermissionsByResourceResponse {
  resource: string;
  permissions: Permission[];
  count: number;
}

export interface PermissionListParams {
  page?: number;
  limit?: number;
  only_active?: boolean;
  resource?: string;
  category?: string;
}

class PermissionsAPI {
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

  // Get paginated permissions
  async getPermissions(params?: PermissionListParams): Promise<PermissionListResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.only_active !== undefined) searchParams.set('only_active', params.only_active.toString());
    if (params?.resource) searchParams.set('resource', params.resource);
    if (params?.category) searchParams.set('category', params.category);

    const query = searchParams.toString();
    return await this.request<PermissionListResponse>(`/permissions/${query ? `?${query}` : ''}`);
  }

  // Get permission by ID
  async getPermission(id: number): Promise<Permission> {
    return await this.request<Permission>(`/permissions/${id}`);
  }

  // Get permission count
  async getPermissionCount(): Promise<PermissionCountResponse> {
    return await this.request<PermissionCountResponse>('/permissions/count');
  }

  // Get permissions by resource
  async getPermissionsByResource(resource: string): Promise<PermissionsByResourceResponse> {
    return await this.request<PermissionsByResourceResponse>(`/permissions/by-resource/${resource}`);
  }

  // Create permission
  async createPermission(permissionData: PermissionCreate): Promise<Permission> {
    return await this.request<Permission>('/permissions/', {
      method: 'POST',
      body: JSON.stringify(permissionData),
    });
  }

  // Update permission
  async updatePermission(id: number, permissionData: PermissionUpdate): Promise<Permission> {
    return await this.request<Permission>(`/permissions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(permissionData),
    });
  }

  // Delete permission
  async deletePermission(id: number): Promise<void> {
    return await this.request<void>(`/permissions/${id}`, {
      method: 'DELETE',
    });
  }
}

export const permissionsAPI = new PermissionsAPI();
