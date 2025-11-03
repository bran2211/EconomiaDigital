import { writable } from 'svelte/store';
import { makeAuthenticatedRequest, clienteAuth } from './clienteAuth';

// Helper para detectar si estamos en el browser
const browser = typeof window !== 'undefined';

export interface CartItem {
  id: string;
  name: string;
  price: number;
  quantity: number;
  image?: string;
  slug?: string;
  variant?: {
    size?: string;
    color?: string;
  };
}

export interface BackendCartItem {
  id: number;
  carrito_id: number;
  producto_id: number;
  nombre_producto: string;
  codigo_producto?: string;
  precio_unitario: number;
  cantidad: number;
  subtotal: number;
  imagen_url?: string;
  created_at: string;
  updated_at?: string;
}

export interface CartState {
  items: CartItem[];
  total: number;
  itemCount: number;
  syncing?: boolean;
  syncedWithBackend?: boolean;
}

const CART_STORAGE_KEY = 'comprafacil-cart';

// Estado inicial del carrito
const initialState: CartState = {
  items: [],
  total: 0,
  itemCount: 0,
  syncing: false,
  syncedWithBackend: false
};

// Función para calcular totales
function calculateTotals(items: CartItem[]): { total: number; itemCount: number } {
  const total = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
  const itemCount = items.reduce((sum, item) => sum + item.quantity, 0);
  return { total, itemCount };
}

// Función para cargar carrito desde localStorage
function loadCartFromStorage(): CartState {
  if (!browser) return initialState;

  try {
    const stored = localStorage.getItem(CART_STORAGE_KEY);
    if (stored) {
      const data = JSON.parse(stored);

      // Si data es un array (formato anterior), convertir al nuevo formato
      if (Array.isArray(data)) {
        const items: CartItem[] = data;
        const { total, itemCount } = calculateTotals(items);
        return { items, total, itemCount };
      }

      // Si data ya es un objeto con la estructura correcta, usarlo directamente
      if (data && typeof data === 'object' && Array.isArray(data.items)) {
        // Recalcular totales por si acaso para mantener consistencia
        const { total, itemCount } = calculateTotals(data.items);
        return { items: data.items, total, itemCount };
      }
    }
  } catch (error) {
    console.error('Error loading cart from storage:', error);
  }

  return initialState;
}

// Función para guardar carrito en localStorage
function saveCartToStorage(state: CartState) {
  if (!browser) return;

  try {
    // Guardar el estado completo del carrito (no solo los items)
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(state));
  } catch (error) {
    console.error('Error saving cart to storage:', error);
  }
}

// Store del carrito
function createCartStore() {
  const { subscribe, set, update } = writable<CartState>(loadCartFromStorage());

  return {
    subscribe,

    // Agregar producto al carrito
    addItem: (product: Omit<CartItem, 'quantity'>, quantity = 1) => {
      update(state => {
        const existingIndex = state.items.findIndex(item =>
          item.id === product.id &&
          JSON.stringify(item.variant) === JSON.stringify(product.variant)
        );

        let newItems: CartItem[];

        if (existingIndex >= 0) {
          // Producto existe, aumentar cantidad
          newItems = state.items.map((item, index) =>
            index === existingIndex
              ? { ...item, quantity: item.quantity + quantity }
              : item
          );
        } else {
          // Producto nuevo
          newItems = [...state.items, { ...product, quantity }];
        }

        const { total, itemCount } = calculateTotals(newItems);
        const newState = { items: newItems, total, itemCount };

        saveCartToStorage(newState);
        return newState;
      });
    },

    // Actualizar cantidad de un producto
    updateQuantity: (productId: string, variant: CartItem['variant'], quantity: number) => {
      update(state => {
        let newItems: CartItem[];

        if (quantity <= 0) {
          // Eliminar producto si cantidad es 0 o menor
          newItems = state.items.filter(item =>
            !(item.id === productId && JSON.stringify(item.variant) === JSON.stringify(variant))
          );
        } else {
          // Actualizar cantidad
          newItems = state.items.map(item =>
            item.id === productId && JSON.stringify(item.variant) === JSON.stringify(variant)
              ? { ...item, quantity }
              : item
          );
        }

        const { total, itemCount } = calculateTotals(newItems);
        const newState = { items: newItems, total, itemCount };

        saveCartToStorage(newState);
        return newState;
      });
    },

    // Eliminar producto del carrito
    removeItem: (productId: string, variant?: CartItem['variant']) => {
      update(state => {
        const newItems = state.items.filter(item =>
          !(item.id === productId && JSON.stringify(item.variant) === JSON.stringify(variant))
        );

        const { total, itemCount } = calculateTotals(newItems);
        const newState = { items: newItems, total, itemCount };

        saveCartToStorage(newState);
        return newState;
      });
    },

    // Limpiar carrito
    clear: () => {
      const newState = initialState;
      saveCartToStorage(newState);
      set(newState);
    },

    // Cargar carrito desde storage (útil para hidratación)
    loadFromStorage: () => {
      set(loadCartFromStorage());
    },

    // Sincronizar carrito con backend
    syncWithBackend: async () => {
      // Verificar si el usuario está autenticado ANTES de iniciar sincronización
      const token = localStorage.getItem('clienteToken');
      if (!token) {
        // No hay token, no sincronizar
        update(state => ({
          ...state,
          syncing: false,
          syncedWithBackend: false
        }));
        return;
      }

      // Verificar si el token no está expirado
      try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        const now = Math.floor(Date.now() / 1000);
        if (payload.exp && payload.exp < now) {
          // Token expirado, limpiar localStorage y no sincronizar
          localStorage.removeItem('clienteToken');
          localStorage.removeItem('clienteData');
          update(state => ({
            ...state,
            syncing: false,
            syncedWithBackend: false
          }));
          return;
        }
      } catch (error) {
        // Token malformado, limpiar y no sincronizar
        localStorage.removeItem('clienteToken');
        localStorage.removeItem('clienteData');
        update(state => ({
          ...state,
          syncing: false,
          syncedWithBackend: false
        }));
        return;
      }

      let currentState: CartState;
      update(state => {
        currentState = { ...state, syncing: true };
        return currentState;
      });

      try {
        // Verificar si el usuario está autenticado desde localStorage también
        const clienteData = localStorage.getItem('clienteData');
        if (!clienteData) {
          // No hay datos de cliente, marcar como no sincronizado
          update(state => ({
            ...state,
            syncing: false,
            syncedWithBackend: false
          }));
          return;
        }

        // Obtener carrito del backend (modo silencioso para evitar redirecciones)
        const response = await makeAuthenticatedRequest('/carrito/', {}, true);
        const backendCart = await response.json();

        if (response.ok) {
          // Convertir items del backend al formato del frontend
          const backendItems: CartItem[] = (backendCart.items || []).map((item: BackendCartItem) => ({
            id: item.producto_id.toString(),
            name: item.nombre_producto,
            price: Math.round(item.precio_unitario * 100), // Convertir de quetzales a centavos
            quantity: item.cantidad,
            image: item.imagen_url,
            slug: item.codigo_producto
          }));

          // Comparar con carrito local
          const localState = currentState!;
          const hasLocalItems = localState.items.length > 0;
          const hasBackendItems = backendItems.length > 0;

          if (hasLocalItems && !hasBackendItems) {
            // Hay items locales pero no en backend - sincronizar hacia backend
            const syncResult = await syncLocalToBackend(localState.items);
            if (syncResult && syncResult.carrito) {
              const newBackendItems: CartItem[] = syncResult.carrito.items.map((item: BackendCartItem) => ({
                id: item.producto_id.toString(),
                name: item.nombre_producto,
                price: Math.round(item.precio_unitario * 100), // Convertir de quetzales a centavos
                quantity: item.cantidad,
                image: item.imagen_url,
                slug: item.codigo_producto
              }));
              const { total, itemCount } = calculateTotals(newBackendItems);
              const newState = {
                items: newBackendItems,
                total,
                itemCount,
                syncing: false,
                syncedWithBackend: true
              };
              saveCartToStorage(newState);
              set(newState);
              return;
            }
          } else if (!hasLocalItems && hasBackendItems) {
            // Hay items en backend pero no locales - cargar desde backend
            const { total, itemCount } = calculateTotals(backendItems);
            const newState = {
              items: backendItems,
              total,
              itemCount,
              syncing: false,
              syncedWithBackend: true
            };
            saveCartToStorage(newState);
            set(newState);
            return;
          } else if (hasLocalItems && hasBackendItems) {
            // Hay items en ambos - usar el backend como fuente de verdad
            const { total, itemCount } = calculateTotals(backendItems);
            const newState = {
              items: backendItems,
              total,
              itemCount,
              syncing: false,
              syncedWithBackend: true
            };
            saveCartToStorage(newState);
            set(newState);
            return;
          }
        }

        // Marcar como sincronizado
        update(state => ({
          ...state,
          syncing: false,
          syncedWithBackend: true
        }));

      } catch (error) {
        console.error('Error sincronizando carrito:', error);
        update(state => ({
          ...state,
          syncing: false,
          syncedWithBackend: false
        }));
      }
    },

    // Agregar producto al backend
    addToBackend: async (productId: string, quantity: number = 1) => {
      try {
        const response = await makeAuthenticatedRequest('/carrito/agregar', {
          method: 'POST',
          body: JSON.stringify({
            producto_id: parseInt(productId),
            cantidad: quantity
          })
        }, true);

        if (response.ok) {
          // NO sincronizar automáticamente para evitar cargar productos viejos del localStorage
          // Solo actualizar el estado local para reflejar que se agregó el producto
          return true;
        }
        return false;
      } catch (error) {
        console.error('Error agregando al backend:', error);
        return false;
      }
    },

    // Actualizar cantidad en backend
    updateBackendQuantity: async (productId: string, quantity: number) => {
      try {
        const response = await makeAuthenticatedRequest(
          `/carrito/actualizar/${productId}`,
          {
            method: 'PUT',
            body: JSON.stringify({
              nueva_cantidad: quantity
            })
          },
          true
        );

        if (response.ok) {
          // NO sincronizar automáticamente para evitar problemas con datos residuales
          return true;
        }
        return false;
      } catch (error) {
        console.error('Error actualizando cantidad en backend:', error);
        return false;
      }
    },

    // Eliminar producto del backend
    removeFromBackend: async (productId: string) => {
      try {
        const response = await makeAuthenticatedRequest(
          `/carrito/remover/${productId}`,
          {
            method: 'DELETE'
          },
          true
        );

        if (response.ok) {
          // NO sincronizar automáticamente para evitar problemas con datos residuales
          return true;
        }
        return false;
      } catch (error) {
        console.error('Error eliminando del backend:', error);
        return false;
      }
    },

    // Limpiar carrito en backend
    clearBackend: async () => {
      try {
        const response = await makeAuthenticatedRequest('/carrito/limpiar', {
          method: 'DELETE'
        }, true);

        if (response.ok) {
          // Limpiar también localmente
          const newState = { ...initialState };
          saveCartToStorage(newState);
          set(newState);
          return true;
        }
        return false;
      } catch (error) {
        console.error('Error limpiando carrito en backend:', error);
        return false;
      }
    },

    // Obtener carrito del backend sin sincronizar localStorage
    getBackendCart: async () => {
      try {
        const response = await makeAuthenticatedRequest('/carrito/', {}, true);
        const backendCart = await response.json();

        if (response.ok) {
          // Convertir items del backend al formato del frontend
          const backendItems: CartItem[] = (backendCart.items || []).map((item: BackendCartItem) => ({
            id: item.producto_id.toString(),
            name: item.nombre_producto,
            price: Math.round(item.precio_unitario * 100),
            quantity: item.cantidad,
            image: item.imagen_url,
            slug: item.codigo_producto
          }));

          const { total, itemCount } = calculateTotals(backendItems);
          return {
            items: backendItems,
            total,
            itemCount,
            syncedWithBackend: true
          };
        }
        return null;
      } catch (error) {
        console.error('Error obteniendo carrito del backend:', error);
        return null;
      }
    }
  };
}

// Función helper para sincronizar carrito local hacia backend
async function syncLocalToBackend(localItems: CartItem[]) {
  try {
    const itemsToSync = localItems.map(item => ({
      producto_id: parseInt(item.id),
      cantidad: item.quantity
    }));

    const response = await makeAuthenticatedRequest('/carrito/sincronizar', {
      method: 'POST',
      body: JSON.stringify({
        items: itemsToSync
      })
    }, true);

    if (response.ok) {
      return await response.json();
    }
    return null;
  } catch (error) {
    console.error('Error sincronizando hacia backend:', error);
    return null;
  }
}

export const cartStore = createCartStore();