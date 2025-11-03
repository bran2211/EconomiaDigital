import { writable } from 'svelte/store';

// Helper para detectar si estamos en el browser
const browser = typeof window !== 'undefined';

export interface User {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  phone?: string;
  isEmailVerified: boolean;
}

export interface UserState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

const USER_STORAGE_KEY = 'comprafacil-user';
const TOKEN_STORAGE_KEY = 'comprafacil-token';

// Estado inicial
const initialState: UserState = {
  user: null,
  isAuthenticated: false,
  isLoading: true
};

// Función para cargar usuario desde localStorage
function loadUserFromStorage(): UserState {
  if (!browser) return initialState;

  try {
    const storedUser = localStorage.getItem(USER_STORAGE_KEY);
    const storedToken = localStorage.getItem(TOKEN_STORAGE_KEY);

    if (storedUser && storedToken) {
      const user: User = JSON.parse(storedUser);
      return {
        user,
        isAuthenticated: true,
        isLoading: false
      };
    }
  } catch (error) {
    console.error('Error loading user from storage:', error);
  }

  return { ...initialState, isLoading: false };
}

// Función para guardar usuario en localStorage
function saveUserToStorage(user: User | null, token?: string) {
  if (!browser) return;

  try {
    if (user && token) {
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
      localStorage.setItem(TOKEN_STORAGE_KEY, token);
    } else {
      localStorage.removeItem(USER_STORAGE_KEY);
      localStorage.removeItem(TOKEN_STORAGE_KEY);
    }
  } catch (error) {
    console.error('Error saving user to storage:', error);
  }
}

// Store del usuario
function createUserStore() {
  const { subscribe, set, update } = writable<UserState>(loadUserFromStorage());

  return {
    subscribe,

    // Iniciar sesión
    login: (user: User, token: string) => {
      const newState: UserState = {
        user,
        isAuthenticated: true,
        isLoading: false
      };

      saveUserToStorage(user, token);
      set(newState);
    },

    // Cerrar sesión
    logout: () => {
      const newState: UserState = {
        user: null,
        isAuthenticated: false,
        isLoading: false
      };

      saveUserToStorage(null);
      set(newState);
    },

    // Actualizar perfil de usuario
    updateProfile: (updatedUser: Partial<User>) => {
      update(state => {
        if (!state.user) return state;

        const newUser = { ...state.user, ...updatedUser };
        const newState = { ...state, user: newUser };

        // Mantener el token existente
        const token = browser ? localStorage.getItem(TOKEN_STORAGE_KEY) : null;
        if (token) {
          saveUserToStorage(newUser, token);
        }

        return newState;
      });
    },

    // Cargar usuario desde storage (útil para hidratación)
    loadFromStorage: () => {
      set(loadUserFromStorage());
    },

    // Establecer estado de carga
    setLoading: (loading: boolean) => {
      update(state => ({ ...state, isLoading: loading }));
    }
  };
}

export const userStore = createUserStore();

// Helper para obtener el token de autenticación
export function getAuthToken(): string | null {
  if (!browser) return null;
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}