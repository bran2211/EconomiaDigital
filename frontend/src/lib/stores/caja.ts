import { writable, derived } from 'svelte/store';
import { currentUser } from './auth';
import { ventasAPI, type CajaUsuario } from '../api/ventas';

interface CajaState {
  caja: CajaUsuario | null;
  isLoading: boolean;
  error: string | null;
  canCreateVentas: boolean;
}

const initialState: CajaState = {
  caja: null,
  isLoading: false,
  error: null,
  canCreateVentas: false,
};

function createCajaStore() {
  const { subscribe, set, update } = writable<CajaState>(initialState);

  return {
    subscribe,

    // Load user's caja information
    loadUserCaja: async (userId: number) => {
      update(state => ({ ...state, isLoading: true, error: null }));

      try {
        const caja = await ventasAPI.getCajaUsuario(userId);

        update(state => ({
          ...state,
          caja,
          canCreateVentas: caja !== null,
          isLoading: false,
        }));

        return caja;
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'Error al cargar información de caja';

        update(state => ({
          ...state,
          caja: null,
          canCreateVentas: false,
          isLoading: false,
          error: errorMessage,
        }));

        return null;
      }
    },

    // Reset caja state
    reset: () => {
      set(initialState);
    },

    // Clear error
    clearError: () => {
      update(state => ({ ...state, error: null }));
    },
  };
}

export const cajaStore = createCajaStore();

// Derived stores for convenience
export const userCaja = derived(cajaStore, $caja => $caja.caja);
export const canCreateVentas = derived(cajaStore, $caja => $caja.canCreateVentas);
export const cajaLoading = derived(cajaStore, $caja => $caja.isLoading);
export const cajaError = derived(cajaStore, $caja => $caja.error);

// Auto-load caja when user changes
currentUser.subscribe((user) => {
  if (user) {
    cajaStore.loadUserCaja(user.id);
  } else {
    cajaStore.reset();
  }
});