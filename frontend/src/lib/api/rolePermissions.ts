import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface RolePermissionsResponse {
  role_id: number;
  role_name: string;
  permissions: Array<{
    id: number;
    name: string;
    display_name: string;
    description: string;
    resource: string;
    action: string;
    category?: string;
  }>;
  total: number;
}

export interface AssignPermissionsRequest {
  permission_ids: number[];
}

export interface AssignPermissionsResponse {
  role_id: number;
  role_name: string;
  assigned_permissions: number[];
  total_assigned: number;
  message: string;
}

export interface RevokePermissionsResponse {
  role_id: number;
  role_name: string;
  revoked_permissions: number[];
  total_revoked: number;
  message: string;
}

class RolePermissionsAPI {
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

  // Get permissions for a specific role
  async getRolePermissions(roleId: number): Promise<RolePermissionsResponse> {
    return await this.request<RolePermissionsResponse>(`/role-permissions/${roleId}`);
  }

  // Assign permissions to a role (adds without removing existing)
  async assignPermissions(roleId: number, permissionIds: number[]): Promise<AssignPermissionsResponse> {
    return await this.request<AssignPermissionsResponse>(`/role-permissions/${roleId}/assign`, {
      method: 'POST',
      body: JSON.stringify({ permission_ids: permissionIds }),
    });
  }

  // Revoke permissions from a role
  async revokePermissions(roleId: number, permissionIds: number[]): Promise<RevokePermissionsResponse> {
    return await this.request<RevokePermissionsResponse>(`/role-permissions/${roleId}/revoke`, {
      method: 'DELETE',
      body: JSON.stringify({ permission_ids: permissionIds }),
    });
  }

  // Sync permissions (replace all existing permissions with new ones)
  async syncPermissions(roleId: number, permissionIds: number[]): Promise<RolePermissionsResponse> {
    return await this.request<RolePermissionsResponse>(`/role-permissions/${roleId}/sync`, {
      method: 'PUT',
      body: JSON.stringify({ permission_ids: permissionIds }),
    });
  }
}

export const rolePermissionsAPI = new RolePermissionsAPI();
