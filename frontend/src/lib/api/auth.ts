import type { User, AuthTokens } from '../stores/auth';
import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface LoginRequest {
  login: string;
  password: string;
}

export interface LoginResponse {
  user: User;
  tokens: AuthTokens;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

export interface ApiError {
  detail: string;
}

class AuthAPI {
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

  // Login user
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    return await this.request<LoginResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
  }

  // Refresh token
  async refreshToken(refreshToken: string): Promise<AuthTokens> {
    const payload: RefreshTokenRequest = { refresh_token: refreshToken };
    return await this.request<AuthTokens>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  }

  // Logout user
  async logout(): Promise<{ message: string }> {
    try {
      return await this.request<{ message: string }>('/auth/logout', {
        method: 'POST',
      });
    } catch (error) {
      // Si el token expiró (401), ignorar el error
      // El logout se procesará localmente de todas formas
      if (error instanceof Error && error.message.includes('401')) {
        console.warn('[Auth] Token expirado en logout - procesando localmente');
        return { message: 'Sesión cerrada localmente' };
      }
      // Re-lanzar otros errores
      throw error;
    }
  }

  // Get current user info
  async getCurrentUser(): Promise<User> {
    return await this.request<User>('/auth/me');
  }

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    return await this.request<{ status: string }>('/health');
  }
}

export const authAPI = new AuthAPI();
