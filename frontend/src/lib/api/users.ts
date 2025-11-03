import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface User {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  phone?: string;
  role: 'admin' | 'manager' | 'sales';  // Sistema antiguo
  role_id?: number | null;  // Sistema nuevo de roles
  role_name?: string | null;  // Nombre del rol del sistema nuevo
  is_active: boolean;
  deleted_at?: string;
  deleted_by?: number;
  created_at: string;
  updated_at?: string;
}

export interface UserCreate {
  email: string;
  username: string;
  password: string;
  first_name: string;
  last_name: string;
  phone?: string;
  role: 'admin' | 'manager' | 'sales';
}

export interface UserUpdate {
  email?: string;
  username?: string;
  first_name?: string;
  last_name?: string;
  phone?: string;
  role?: 'admin' | 'manager' | 'sales';  // Mantenido por compatibilidad
  role_id?: number | null;  // Nuevo sistema de roles
  is_active?: boolean;
}

export interface UserPasswordChange {
  current_password: string;
  new_password: string;
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface UserPaginatedResponse {
  users: User[];
  pagination: PaginationInfo;
}

export interface UserStatusResponse {
  success: boolean;
  message: string;
}

export interface UserListParams {
  page?: number;
  limit?: number;
  search?: string;
  role?: 'admin' | 'manager' | 'sales';
  is_active?: boolean;
  branch_id?: number;
  include_deleted?: boolean;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

class UsersAPI {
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

  // Get paginated users
  async getUsers(params?: UserListParams): Promise<UserPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.role) searchParams.set('role', params.role);
    if (params?.is_active !== undefined) searchParams.set('is_active', params.is_active.toString());
    if (params?.branch_id) searchParams.set('branch_id', params.branch_id.toString());
    if (params?.include_deleted) searchParams.set('include_deleted', params.include_deleted.toString());
    if (params?.order_by) searchParams.set('order_by', params.order_by);
    if (params?.order_direction) searchParams.set('order_direction', params.order_direction);

    const query = searchParams.toString();
    return await this.request<UserPaginatedResponse>(`/users/${query ? `?${query}` : ''}`);
  }

  // Get user by ID
  async getUser(id: number): Promise<User> {
    return await this.request<User>(`/users/${id}`);
  }

  // Create user
  async createUser(userData: UserCreate): Promise<User> {
    return await this.request<User>('/users/', {
      method: 'POST',
      body: JSON.stringify(userData),
    });
  }

  // Update user
  async updateUser(id: number, userData: UserUpdate): Promise<User> {
    return await this.request<User>(`/users/${id}`, {
      method: 'PUT',
      body: JSON.stringify(userData),
    });
  }

  // Soft delete user
  async deleteUser(id: number, deletedBy: number): Promise<UserStatusResponse> {
    return await this.request<UserStatusResponse>(`/users/${id}?deleted_by=${deletedBy}`, {
      method: 'DELETE',
    });
  }

  // Restore user
  async restoreUser(id: number): Promise<UserStatusResponse> {
    return await this.request<UserStatusResponse>(`/users/${id}/restore`, {
      method: 'PATCH',
    });
  }

  // Activate user
  async activateUser(id: number): Promise<UserStatusResponse> {
    return await this.request<UserStatusResponse>(`/users/${id}/activate`, {
      method: 'PATCH',
    });
  }

  // Deactivate user
  async deactivateUser(id: number): Promise<UserStatusResponse> {
    return await this.request<UserStatusResponse>(`/users/${id}/deactivate`, {
      method: 'PATCH',
    });
  }

  // Change password
  async changePassword(id: number, passwordData: UserPasswordChange): Promise<UserStatusResponse> {
    return await this.request<UserStatusResponse>(`/users/${id}/password`, {
      method: 'PATCH',
      body: JSON.stringify(passwordData),
    });
  }

  // Get deleted users
  async getDeletedUsers(params?: { page?: number; limit?: number; search?: string }): Promise<UserPaginatedResponse> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<UserPaginatedResponse>(`/users/deleted${query ? `?${query}` : ''}`);
  }
}

export const usersAPI = new UsersAPI();
