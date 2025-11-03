import { writable, derived } from 'svelte/store';
import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';
import { systemNotifications } from './systemNotifications';

export interface User {
  id: number;
  email: string;
  username: string;
  first_name: string;
  last_name: string;
  phone?: string;
  role: string;
  role_id?: number; // Add role_id to the interface
  is_active: boolean;
  created_at: string;
  updated_at?: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

interface AuthState {
  user: User | null;
  tokens: AuthTokens | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  error: string | null;
  rememberMe: boolean;
}

const initialState: AuthState = {
  user: null,
  tokens: null,
  isLoading: true, // Start with loading to check existing session
  isAuthenticated: false,
  error: null,
  rememberMe: false,
};

// Create the writable store
function createAuthStore() {
  const { subscribe, set, update } = writable<AuthState>(initialState);

  // Token refresh interval
  let refreshInterval: NodeJS.Timeout | null = null;

  // Inactivity tracking
  let inactivityTimer: NodeJS.Timeout | null = null;
  let lastActivityTime: number = Date.now();
  const INACTIVITY_TIMEOUT = 15 * 60 * 1000; // 15 minutos de inactividad

  return {
    subscribe,
    
    // Initialize auth state from storage
    init: async () => {
      update(state => ({ ...state, isLoading: true }));

      try {
        const accessToken = Cookies.get('access_token');
        const refreshToken = Cookies.get('refresh_token');
        const userData = localStorage.getItem('user_data');
        const rememberMe = localStorage.getItem('remember_me') === 'true';



        if (accessToken && refreshToken && userData) {
          const user = JSON.parse(userData);
          const tokens = {
            access_token: accessToken,
            refresh_token: refreshToken,
            token_type: 'bearer',
            expires_in: 300, // 5 minutes
          };

          update(state => ({
            ...state,
            user,
            tokens,
            isAuthenticated: true,
            isLoading: false,
            rememberMe,
          }));

          // Load user permissions
          try {
            const { loadUserPermissions } = await import('./permissions');
            await loadUserPermissions();
          } catch (error) {
            console.error('Error loading user permissions on init:', error);
          }

          // Try to refresh the token immediately to ensure it's valid
          refreshTokenImmediately(refreshToken);

          // Setup auto-refresh
          setupTokenRefresh(refreshToken);

          // Setup inactivity monitor
          setupInactivityMonitor();
        } else {
          // No tokens found, user is not authenticated
          update(state => ({
            ...state,
            isLoading: false,
            isAuthenticated: false,
            user: null,
            tokens: null
          }));
        }
      } catch (error) {
        console.error('Error initializing auth:', error);
        update(state => ({
          ...state,
          isLoading: false,
          isAuthenticated: false,
          user: null,
          tokens: null
        }));
      }
    },

    // Login action
    login: async (user: User, tokens: AuthTokens, rememberMe: boolean = false) => {
      // Store tokens in cookies (secure in production, not in development)
      const isProduction = window.location.protocol === 'https:';
      const cookieOptions = {
        secure: isProduction,
        sameSite: 'strict' as const,
        expires: rememberMe ? 30 : undefined, // 30 days if remember me, session only otherwise
      };

      Cookies.set('access_token', tokens.access_token, {
        ...cookieOptions,
        expires: rememberMe ? 1/48 : undefined, // 30 minutes if remember me, session otherwise
      });

      Cookies.set('refresh_token', tokens.refresh_token, cookieOptions);

      // Store user data and preferences in localStorage
      localStorage.setItem('user_data', JSON.stringify(user));
      localStorage.setItem('remember_me', rememberMe.toString());

      update(state => ({
        ...state,
        user,
        tokens,
        isAuthenticated: true,
        isLoading: false,
        error: null,
        rememberMe,
      }));

      // Setup auto-refresh
      setupTokenRefresh(tokens.refresh_token);

      // Setup inactivity monitor
      setupInactivityMonitor();

      // Load user permissions
      try {
        const { loadUserPermissions } = await import('./permissions');
        await loadUserPermissions();
      } catch (error) {
        console.error('Error loading user permissions:', error);
      }
    },

    // Logout action
    logout: async () => {
      // Clear tokens from cookies
      Cookies.remove('access_token');
      Cookies.remove('refresh_token');

      // Clear user data from localStorage
      localStorage.removeItem('user_data');
      localStorage.removeItem('remember_me');

      // Clear refresh interval
      if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
      }

      // Stop inactivity monitor
      stopInactivityMonitor();

      // Clear user permissions
      try {
        const { clearUserPermissions } = await import('./permissions');
        clearUserPermissions();
      } catch (error) {
        console.error('Error clearing user permissions:', error);
      }

      // CRÍTICO: Detener polling de notificaciones y limpiar estado
      try {
        systemNotifications.cleanup();
      } catch (error) {
        console.error('Error clearing system notifications:', error);
      }

      update(state => ({
        ...state,
        user: null,
        tokens: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,
        rememberMe: false,
      }));

      // Redirect to home page if not already there
      if (typeof window !== 'undefined' && window.location.pathname !== '/') {
        window.location.href = '/';
      }
    },

    // Update tokens (for refresh)
    updateTokens: (tokens: AuthTokens) => {
      const isProduction = window.location.protocol === 'https:';
      const cookieOptions = {
        secure: isProduction,
        sameSite: 'strict' as const,
      };

      // Get current rememberMe setting
      const rememberMe = localStorage.getItem('remember_me') === 'true';

      Cookies.set('access_token', tokens.access_token, {
        ...cookieOptions,
        expires: rememberMe ? 1/48 : undefined, // 30 minutes if remember me
      });

      update(state => ({ ...state, tokens }));
    },

    // Set loading state
    setLoading: (loading: boolean) => {
      update(state => ({ ...state, isLoading: loading }));
    },

    // Set error state
    setError: (error: string | null) => {
      update(state => ({ ...state, error, isLoading: false }));
    },

    // Clear error
    clearError: () => {
      update(state => ({ ...state, error: null }));
    },
  };

  // Refresh token immediately
  async function refreshTokenImmediately(refreshToken: string) {
    try {
      const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });

      if (response.ok) {
        const newTokens = await response.json();
        authStore.updateTokens(newTokens);
      } else {
        // Token refresh failed, logout user
        console.warn('Token refresh failed during init, logging out user');
        authStore.logout();
      }
    } catch (error) {
      // Network error or other issue, logout user
      console.warn('Error refreshing token during init, logging out user:', error);
      authStore.logout();
    }
  }

  // Setup automatic token refresh
  function setupTokenRefresh(refreshToken: string) {
    if (refreshInterval) {
      clearInterval(refreshInterval);
    }

    // Refresh token every 25 minutes (5 minutes before 30 min expiry)
    // SOLO si hubo actividad reciente (no refrescar en sesiones inactivas)
    refreshInterval = setInterval(async () => {
      const timeSinceLastActivity = Date.now() - lastActivityTime;

      // Si ha pasado más del timeout de inactividad, no refrescar (dejar que expire)
      if (timeSinceLastActivity >= INACTIVITY_TIMEOUT) {
        console.log('[Auth] Sesión inactiva - no se refresca el token');
        return;
      }

      try {
        const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });

        if (response.ok) {
          const newTokens = await response.json();
          authStore.updateTokens(newTokens);
        } else {
          // Refresh failed, logout user
          authStore.logout();
        }
      } catch (error) {
        console.error('Error refreshing token:', error);
        authStore.logout();
      }
    }, 25 * 60 * 1000); // 25 minutes
  }

  // Monitorear inactividad del usuario
  function setupInactivityMonitor() {
    // Limpiar monitor existente
    stopInactivityMonitor();

    // Resetear tiempo de actividad
    lastActivityTime = Date.now();

    // Eventos que indican actividad del usuario
    const activityEvents = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];

    const resetInactivityTimer = () => {
      lastActivityTime = Date.now();

      // Reiniciar el timer de inactividad
      if (inactivityTimer) {
        clearTimeout(inactivityTimer);
      }

      inactivityTimer = setTimeout(() => {
        console.log('[Auth] Sesión expirada por inactividad');
        authStore.logout();
      }, INACTIVITY_TIMEOUT);
    };

    // Registrar listeners de actividad
    if (typeof window !== 'undefined') {
      activityEvents.forEach(event => {
        window.addEventListener(event, resetInactivityTimer, { passive: true });
      });

      // Iniciar el timer por primera vez
      resetInactivityTimer();
    }
  }

  // Detener monitoreo de inactividad
  function stopInactivityMonitor() {
    if (inactivityTimer) {
      clearTimeout(inactivityTimer);
      inactivityTimer = null;
    }

    // Remover listeners
    const activityEvents = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click'];
    if (typeof window !== 'undefined') {
      activityEvents.forEach(event => {
        window.removeEventListener(event, () => {});
      });
    }
  }
}

// Create and export the store
export const authStore = createAuthStore();

// Derived stores for convenience
export const isAuthenticated = derived(authStore, $auth => $auth.isAuthenticated);
export const currentUser = derived(authStore, $auth => $auth.user);
export const isLoading = derived(authStore, $auth => $auth.isLoading);
export const authError = derived(authStore, $auth => $auth.error);

// Auto-initialize the auth store when this module is imported
// This ensures authentication state is checked regardless of which layout is used
if (typeof window !== 'undefined') {
  // Only initialize in browser environment
  authStore.init();
}
