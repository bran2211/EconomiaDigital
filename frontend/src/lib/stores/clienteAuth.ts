import { writable } from 'svelte/store';
import { API_BASE_URL } from '../../config/env';

interface Cliente {
  id: number;
  nombres: string;
  apellidos: string;
  email: string;
  telefono: string;
  direccion: string;
  email_verificado: boolean;
  activo: boolean;
  created_at: string;
}

interface AuthState {
  isAuthenticated: boolean;
  cliente: Cliente | null;
  token: string | null;
  loading: boolean;
}

const initialState: AuthState = {
  isAuthenticated: false,
  cliente: null,
  token: null,
  loading: false
};

// Store principal de autenticación
function createClienteAuthStore() {
  const { subscribe, set, update } = writable<AuthState>(initialState);

  return {
    subscribe,

    // Inicializar desde localStorage
    init() {
      try {
        const token = localStorage.getItem('clienteToken');
        const clienteData = localStorage.getItem('clienteData');

        if (token && clienteData) {
          // Verificar si el token no está expirado
          try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            const now = Math.floor(Date.now() / 1000);
            if (payload.exp && payload.exp < now) {
              this.logout();
              return;
            }
          } catch (tokenError) {
            this.logout();
            return;
          }

          const cliente = JSON.parse(clienteData);
          set({
            isAuthenticated: true,
            cliente,
            token,
            loading: false
          });
        } else {
          set({
            isAuthenticated: false,
            cliente: null,
            token: null,
            loading: false
          });
        }
      } catch (error) {
        console.error('Error al inicializar auth:', error);
        this.logout();
      }
    },

    // Login exitoso
    login(token: string, cliente: Cliente) {
      localStorage.setItem('clienteToken', token);
      localStorage.setItem('clienteData', JSON.stringify(cliente));

      set({
        isAuthenticated: true,
        cliente,
        token,
        loading: false
      });
    },

    // Logout
    logout() {
      localStorage.removeItem('clienteToken');
      localStorage.removeItem('clienteData');

      set({
        isAuthenticated: false,
        cliente: null,
        token: null,
        loading: false
      });
    },

    // Actualizar datos del cliente
    updateCliente(cliente: Cliente) {
      localStorage.setItem('clienteData', JSON.stringify(cliente));

      update(state => ({
        ...state,
        cliente
      }));
    },

    // Establecer estado de loading
    setLoading(loading: boolean) {
      update(state => ({
        ...state,
        loading
      }));
    },

    // Verificar si el token sigue siendo válido
    async checkTokenValidity(): Promise<boolean> {
      const token = localStorage.getItem('clienteToken');

      if (!token) {
        this.logout();
        return false;
      }

      try {
        const response = await fetch(resolveUrl('/auth/verify-token'), {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });

        if (response.ok) {
          return true;
        } else {
          this.logout();
          return false;
        }
      } catch (error) {
        console.error('Error verificando token:', error);
        this.logout();
        return false;
      }
    }
  };
}

// Store exportado
export const clienteAuth = createClienteAuthStore();

// Helper para hacer peticiones autenticadas
export async function makeAuthenticatedRequest(url: string, options: RequestInit = {}, silentMode = false) {
  const token = localStorage.getItem('clienteToken');

  if (!token) {
    throw new Error('No hay token de autenticación');
  }

  const defaultHeaders = {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  };

  const mergedOptions: RequestInit = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers
    }
  };

  const response = await fetch(resolveUrl(url), mergedOptions);

  // Si el token expiró, hacer logout solo si no está en modo silencioso
  if (response.status === 401) {
    console.warn('Petición devolvió 401. Modo silencioso:', silentMode);

    // Solo hacer logout si no está en modo silencioso
    if (!silentMode) {
      clienteAuth.logout();
      window.location.href = '/auth';
    }

    throw new Error('Sesión expirada');
  }

  return response;
}

// Helper para obtener headers de autenticación
export function getAuthHeaders() {
  const token = localStorage.getItem('clienteToken');

  if (!token) {
    throw new Error('No hay token de autenticación');
  }

  return {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  };
}
function resolveUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
}
