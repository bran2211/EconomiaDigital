import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface Branch {
  id: number;
  name: string;
  address: string;
  phone?: string;
  is_active: boolean;
  is_main: boolean;
  created_at: string;
  updated_at?: string;
}

export interface BranchCreate {
  name: string;
  address: string;
  phone?: string;
}

export interface BranchUpdate {
  name?: string;
  address?: string;
  phone?: string;
  is_active?: boolean;
  is_main?: boolean;
}

export interface UserResponse {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  phone?: string;
  role: 'admin' | 'manager' | 'sales';
  is_active: boolean;
  deleted_at?: string;
  deleted_by?: number;
  created_at: string;
  updated_at?: string;
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface BranchUsersPaginated {
  users: UserResponse[];
  branch: Branch;
  pagination: PaginationInfo;
}

export interface BranchListParams {
  is_active?: boolean;
}

export interface BranchUsersParams {
  page?: number;
  limit?: number;
}

export interface AssignmentResponse {
  message: string;
}

class BranchesAPI {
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

  // Get all branches
  async getBranches(params?: BranchListParams): Promise<Branch[]> {
    const searchParams = new URLSearchParams();
    
    if (params?.is_active !== undefined) {
      searchParams.set('is_active', params.is_active.toString());
    }

    const query = searchParams.toString();
    return await this.request<Branch[]>(`/branches/${query ? `?${query}` : ''}`);
  }

  // Get branch by ID
  async getBranch(id: number): Promise<Branch> {
    return await this.request<Branch>(`/branches/${id}`);
  }

  // Create branch
  async createBranch(branchData: BranchCreate): Promise<Branch> {
    return await this.request<Branch>('/branches/', {
      method: 'POST',
      body: JSON.stringify(branchData),
    });
  }

  // Update branch
  async updateBranch(id: number, branchData: BranchUpdate): Promise<Branch> {
    return await this.request<Branch>(`/branches/${id}`, {
      method: 'PUT',
      body: JSON.stringify(branchData),
    });
  }

  // Delete branch
  async deleteBranch(id: number): Promise<{ message: string }> {
    return await this.request<{ message: string }>(`/branches/${id}`, {
      method: 'DELETE',
    });
  }

  // Get users of a branch (paginated)
  async getBranchUsers(branchId: number, params?: BranchUsersParams): Promise<BranchUsersPaginated> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());

    const query = searchParams.toString();
    return await this.request<BranchUsersPaginated>(`/branches/${branchId}/users${query ? `?${query}` : ''}`);
  }

  // Assign user to branch
  async assignUserToBranch(userId: number, branchId: number): Promise<AssignmentResponse> {
    return await this.request<AssignmentResponse>(`/branches/users/${userId}/assign?branch_id=${branchId}`, {
      method: 'POST',
    });
  }

  // Reassign user to different branch
  async reassignUserToBranch(userId: number, newBranchId: number): Promise<AssignmentResponse> {
    return await this.request<AssignmentResponse>(`/branches/users/${userId}/reassign?new_branch_id=${newBranchId}`, {
      method: 'PUT',
    });
  }

  // Remove user from branch
  async removeUserFromBranch(userId: number, branchId: number): Promise<AssignmentResponse> {
    return await this.request<AssignmentResponse>(`/branches/users/${userId}/branches/${branchId}`, {
      method: 'DELETE',
    });
  }

  // Set branch as main
  async setAsMainBranch(id: number): Promise<{ message: string }> {
    return await this.request<{ message: string }>(`/branches/${id}/set-main`, {
      method: 'PUT',
    });
  }

  // Método temporal para obtener sucursales desde productos (hasta tener el módulo completo)
  async getSucursalesFromProductos(): Promise<Branch[]> {
    return await this.request<Branch[]>('/productos/sucursales');
  }
}

export const branchesAPI = new BranchesAPI();
