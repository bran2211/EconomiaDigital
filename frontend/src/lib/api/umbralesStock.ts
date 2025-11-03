import { API_BASE_URL } from '../../config/env';
/**
 * API Client para gestión de umbrales de stock
 */

export interface UmbralStock {
  id: number;
  producto_id: number;
  umbral_minimo: number;
  umbral_critico: number;
  notificar_al_llegar: boolean;
  ultima_notificacion: string | null;
  activo: boolean;
  created_at: string;
  updated_at: string;
}

export interface UmbralStockCreate {
  producto_id: number;
  umbral_minimo: number;
  umbral_critico: number;
  notificar_al_llegar?: boolean;
  activo?: boolean;
}

export interface UmbralStockUpdate {
  umbral_minimo?: number;
  umbral_critico?: number;
  notificar_al_llegar?: boolean;
  activo?: boolean;
}

export interface ProductoConStock {
  producto_id: number;
  producto_nombre: string;
  stock_actual: number;
  umbral_minimo: number;
  umbral_critico: number;
  tiene_umbral: boolean;
  umbral_id?: number;
  umbral_activo?: boolean;
  estado: 'ok' | 'bajo' | 'critico';
}

export interface MonitoreoResult {
  productos_revisados: number;
  notificaciones_creadas: number;
  productos_stock_bajo: number;
  productos_stock_critico: number;
}

export interface UmbralesStockListResponse {
  umbrales: UmbralStock[];
  total: number;
}

class UmbralesStockAPI {
  private getAuthHeader(): HeadersInit {
    // Obtener token de cookies
    const token = document.cookie
      .split('; ')
      .find(row => row.startsWith('access_token='))
      ?.split('=')[1];

    return {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {})
    };
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;

    const response = await fetch(url, {
      ...options,
      headers: {
        ...this.getAuthHeader(),
        ...options.headers,
      },
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Error desconocido' }));
      throw new Error(error.detail || `Error ${response.status}`);
    }

    return response.json();
  }

  /**
   * Obtener todos los umbrales configurados
   */
  async getUmbrales(
    soloActivos: boolean = true
  ): Promise<UmbralStock[]> {
    const response = await this.request<UmbralesStockListResponse>(
      `/umbrales-stock/?solo_activos=${soloActivos}`
    );
    return response.umbrales;
  }

  /**
   * Obtener umbral de un producto específico
   */
  async getUmbralByProducto(productoId: number): Promise<UmbralStock | null> {
    try {
      return await this.request<UmbralStock>(
        `/umbrales-stock/producto/${productoId}`
      );
    } catch (error) {
      // Si no existe, retornar null
      if (error instanceof Error && error.message.includes('404')) {
        return null;
      }
      throw error;
    }
  }

  /**
   * Crear un nuevo umbral
   */
  async createUmbral(data: UmbralStockCreate): Promise<UmbralStock> {
    return this.request<UmbralStock>('/umbrales-stock/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  /**
   * Actualizar un umbral existente
   */
  async updateUmbral(
    umbralId: number,
    data: UmbralStockUpdate
  ): Promise<UmbralStock> {
    return this.request<UmbralStock>(`/umbrales-stock/${umbralId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  /**
   * Eliminar un umbral
   */
  async deleteUmbral(umbralId: number): Promise<{ message: string }> {
    return this.request<{ message: string }>(
      `/umbrales-stock/${umbralId}`,
      { method: 'DELETE' }
    );
  }

  /**
   * Activar monitoreo de un umbral
   */
  async activarUmbral(umbralId: number): Promise<UmbralStock> {
    return this.request<UmbralStock>(
      `/umbrales-stock/${umbralId}/activar`,
      { method: 'POST' }
    );
  }

  /**
   * Desactivar monitoreo de un umbral
   */
  async desactivarUmbral(umbralId: number): Promise<UmbralStock> {
    return this.request<UmbralStock>(
      `/umbrales-stock/${umbralId}/desactivar`,
      { method: 'POST' }
    );
  }

  /**
   * Obtener productos con stock bajo
   */
  async getProductosStockBajo(): Promise<ProductoConStock[]> {
    return this.request<ProductoConStock[]>(
      '/umbrales-stock/productos-stock-bajo'
    );
  }

  /**
   * Ejecutar monitoreo manual
   */
  async ejecutarMonitoreo(): Promise<MonitoreoResult> {
    return this.request<MonitoreoResult>(
      '/umbrales-stock/ejecutar-monitoreo',
      { method: 'POST' }
    );
  }

  /**
   * Obtener todos los productos con información de umbrales y stock
   * (Combinando datos de productos y umbrales)
   */
  async getProductosConUmbrales(): Promise<ProductoConStock[]> {
    try {
      // Obtener productos - usar página 1 y límite 100 (máximo permitido)
      // Si hay más de 100 productos, podríamos hacer paginación, pero por ahora obtenemos los primeros 100
      const productosResponse = await fetch(`${API_BASE_URL}/productos/?page=1&limit=100`, {
        headers: this.getAuthHeader()
      });

      if (!productosResponse.ok) {
        throw new Error('Error al obtener productos');
      }

      const { productos } = await productosResponse.json();

      // Obtener todos los umbrales (activos e inactivos)
      const umbrales = await this.getUmbrales(false);

      // Crear mapa de umbrales por producto_id
      const umbralesMap = new Map(
        umbrales.map(u => [u.producto_id, u])
      );

      // Combinar información
      const productosConUmbrales: ProductoConStock[] = productos.map((producto: any) => {
        const umbral = umbralesMap.get(producto.id);
        // El backend devuelve 'saldo' como stock
        const stockActual = producto.saldo || 0;

        let estado: 'ok' | 'bajo' | 'critico' = 'ok';

        // Solo evaluar el estado si el umbral está activo
        if (umbral && umbral.activo) {
          if (stockActual <= umbral.umbral_critico) {
            estado = 'critico';
          } else if (stockActual <= umbral.umbral_minimo) {
            estado = 'bajo';
          }
        }

        return {
          producto_id: producto.id,
          producto_nombre: producto.nombre,
          stock_actual: stockActual,
          umbral_minimo: umbral?.umbral_minimo || 0,
          umbral_critico: umbral?.umbral_critico || 0,
          tiene_umbral: !!umbral,
          umbral_id: umbral?.id,
          umbral_activo: umbral?.activo ?? false,
          estado
        };
      });

      return productosConUmbrales;
    } catch (error) {
      console.error('Error obteniendo productos con umbrales:', error);
      throw error;
    }
  }
}

// Instancia singleton
export const umbralesStockAPI = new UmbralesStockAPI();
