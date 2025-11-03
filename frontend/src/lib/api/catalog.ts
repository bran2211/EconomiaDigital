/**
 * API service para el catálogo público de la tienda
 * No requiere autenticación
 */

import { API_BASE_URL } from '../../config/env';

export interface ProductoCatalogo {
  id: number;
  codigo: string;
  nombre: string;
  descripcion?: string;
  precio_unitario: string; // Viene como string del backend
  stock_disponible?: number | string; // Puede venir como number o string
  saldo?: number | string; // Campo alternativo para stock
  en_stock: boolean;
  is_status: boolean;
  clase_id?: number; // Viene como clase_id del backend
  tipo_id?: number; // Viene como tipo_id del backend
  marca?: string;
  modelo?: string;
  slug?: string; // El backend ya incluye slug
  imagenes?: ProductoImagen[];
  imagen_principal?: ProductoImagen; // Imagen principal calculada
  created_at?: string;
  updated_at?: string;

  // Campos de ofertas
  en_oferta?: boolean;
  precio_oferta?: string | number;
  descuento_porcentaje?: number;
  fecha_inicio_oferta?: string;
  fecha_fin_oferta?: string;
}

export interface ProductoDetalle extends ProductoCatalogo {
  disponibilidad_sucursales: DisponibilidadSucursal[];
}

export interface ProductoImagen {
  id: number;
  producto_id: number;
  filename?: string;
  url: string;
  alt_text?: string;
  orden: number;
  is_primary?: boolean; // Campo opcional para compatibilidad
  es_principal?: boolean; // Campo del backend real
}

export interface DisponibilidadSucursal {
  sucursal_id: number;
  disponible: boolean;
  cantidad_disponible: number;
}

export interface CategoriaCatalogo {
  id: number;
  nombre: string;
  descripcion?: string;
  total_productos?: number;
}

export interface TipoCatalogo {
  id: number;
  nombre: string;
  descripcion?: string;
  clase_id: number;
  total_productos?: number;
}

export interface CatalogoResponse {
  productos: ProductoCatalogo[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CategoriasResponse {
  categorias: CategoriaCatalogo[];
  total: number;
}

export interface TiposResponse {
  tipos: TipoCatalogo[];
  total: number;
}

export interface BusquedaResponse {
  resultados: {
    id: number;
    nombre: string;
    codigo: string;
    precio_unitario: number;
    stock_disponible: number;
    imagen_principal?: string;
  }[];
  total: number;
  termino_busqueda: string;
}

export interface RespuestaPaginada<T> {
  productos: T[];
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface FiltrosCatalogo {
  page?: number;
  limit?: number;
  search?: string;
  clase_id?: number;
  tipo_id?: number;
  precio_min?: number;
  precio_max?: number;
  solo_disponibles?: boolean;
  orden?: 'nombre' | 'precio' | 'fecha';
  direccion?: 'asc' | 'desc';
}

class CatalogAPI {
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

  /**
   * Obtiene el catálogo de productos con filtros
   */
  async getProductos(filtros: FiltrosCatalogo = {}): Promise<CatalogoResponse> {
    const searchParams = new URLSearchParams();

    if (filtros.page) searchParams.set('page', filtros.page.toString());
    if (filtros.limit) searchParams.set('limit', filtros.limit.toString());
    if (filtros.search) searchParams.set('search', filtros.search);
    if (filtros.clase_id) searchParams.set('clase_id', filtros.clase_id.toString());
    if (filtros.tipo_id) searchParams.set('tipo_id', filtros.tipo_id.toString());
    if (filtros.precio_min !== undefined) searchParams.set('precio_min', filtros.precio_min.toString());
    if (filtros.precio_max !== undefined) searchParams.set('precio_max', filtros.precio_max.toString());
    if (filtros.solo_disponibles !== undefined) searchParams.set('solo_disponibles', filtros.solo_disponibles.toString());
    if (filtros.orden) searchParams.set('orden', filtros.orden);
    if (filtros.direccion) searchParams.set('direccion', filtros.direccion);

    const query = searchParams.toString();
    const response = await this.request<any>(`/public/productos${query ? `?${query}` : ''}`);

    // Transformar respuesta para que coincida con la interfaz esperada
    const result = {
      productos: response.productos || [],
      total: response.total || 0,
      page: response.page || 1,
      limit: response.limit || 24,
      total_pages: response.pages || Math.ceil((response.total || 0) / (response.limit || 24)),
      has_next: response.has_next || false,
      has_prev: response.has_prev || false
    };

    return result;
  }

  /**
   * Obtiene el detalle de un producto específico por ID
   */
  async getProducto(id: number): Promise<ProductoDetalle> {
    return await this.request<ProductoDetalle>(`/public/productos/${id}`);
  }

  /**
   * Obtiene el detalle de un producto específico por slug
   * Soporta dos formatos:
   * - "producto-123" (formato con ID al final)
   * - "estufa-mabe-4-quemadores" (slug generado por el backend)
   */
  async getProductoPorSlug(slug: string): Promise<ProductoDetalle> {
    // Intentar extraer el ID de diferentes formatos
    let productId: number | null = null;

    // Formato 1: "producto-123" -> extraer "123"
    if (slug.startsWith('producto-')) {
      const idPart = slug.replace('producto-', '');
      productId = parseInt(idPart);
    } else {
      // Formato 2: Verificar si la última parte del slug es un número
      const parts = slug.split('-');
      const lastPart = parts[parts.length - 1];
      if (!isNaN(parseInt(lastPart))) {
        productId = parseInt(lastPart);
      }
    }

    // Si se pudo extraer un ID, intentar obtener el producto
    if (productId && !isNaN(productId)) {
      try {
        return await this.getProducto(productId);
      } catch (error) {
        // Si falla, continuar con búsqueda por slug
        console.warn(`No se pudo obtener producto por ID ${productId}, intentando búsqueda por slug`);
      }
    }

    // Si no se pudo extraer ID o falló la búsqueda, buscar en el catálogo
    // Esto es un fallback costoso pero funcional
    try {
      const catalogo = await this.getProductos({ limit: 1000 });
      const producto = catalogo.productos.find(p => p.slug === slug);

      if (producto) {
        // Obtener el detalle completo del producto encontrado
        return await this.getProducto(producto.id);
      }
    } catch (error) {
      console.error('Error buscando producto por slug en catálogo:', error);
    }

    throw new Error(`No se encontró el producto con slug: ${slug}`);
  }

  /**
   * Obtiene las categorías disponibles
   */
  async getCategorias(soloConProductos: boolean = true): Promise<CategoriasResponse> {
    const searchParams = new URLSearchParams();
    if (soloConProductos) searchParams.set('solo_con_productos', 'true');

    const query = searchParams.toString();
    return await this.request<CategoriasResponse>(`/public/categorias${query ? `?${query}` : ''}`);
  }

  /**
   * Obtiene los tipos disponibles, opcionalmente por clase
   */
  async getTipos(claseId?: number, soloConProductos: boolean = true): Promise<TiposResponse> {
    const searchParams = new URLSearchParams();
    if (claseId) searchParams.set('clase_id', claseId.toString());
    if (soloConProductos) searchParams.set('solo_con_productos', 'true');

    const query = searchParams.toString();
    return await this.request<TiposResponse>(`/public/tipos${query ? `?${query}` : ''}`);
  }

  /**
   * Realiza una búsqueda rápida de productos
   */
  async buscarProductos(termino: string, limite: number = 10): Promise<BusquedaResponse> {
    const searchParams = new URLSearchParams();
    searchParams.set('q', termino);
    searchParams.set('limit', limite.toString());

    return await this.request<BusquedaResponse>(`/public/buscar?${searchParams.toString()}`);
  }

  /**
   * Obtiene productos de una categoría específica
   */
  async getProductosPorCategoria(
    categoriaId: number,
    filtros: Omit<FiltrosCatalogo, 'clase_id'> = {}
  ): Promise<CatalogoResponse> {
    return this.getProductos({
      ...filtros,
      clase_id: categoriaId
    });
  }

  /**
   * Obtiene productos de un tipo específico
   */
  async getProductosPorTipo(
    tipoId: number,
    filtros: Omit<FiltrosCatalogo, 'tipo_id'> = {}
  ): Promise<CatalogoResponse> {
    return this.getProductos({
      ...filtros,
      tipo_id: tipoId
    });
  }


  /**
   * Obtiene productos más vendidos
   */
  async getProductosMasVendidos(limite: number = 12): Promise<ProductoCatalogo[]> {
    // Por ahora ordenamos por fecha (más recientes)
    // En el futuro se puede implementar un ranking de ventas
    const response = await this.getProductos({
      limit: limite,
      orden: 'fecha',
      direccion: 'desc'
    });

    return response.productos;
  }

  /**
   * Obtiene productos nuevos
   */
  async getProductosNuevos(limite: number = 12): Promise<ProductoCatalogo[]> {
    const response = await this.getProductos({
      limit: limite,
      orden: 'fecha',
      direccion: 'desc'
    });

    return response.productos;
  }

  /**
   * Verifica la disponibilidad de un producto
   */
  async verificarDisponibilidad(productoId: number): Promise<boolean> {
    try {
      const producto = await this.getProducto(productoId);
      return producto.en_stock && producto.stock_disponible > 0;
    } catch (error) {
      return false;
    }
  }

  /**
   * Verifica si una oferta está vigente según las fechas
   */
  private isOfertaVigente(producto: ProductoCatalogo): boolean {
    if (!producto.en_oferta) return false;

    const now = new Date();

    if (producto.fecha_inicio_oferta) {
      const inicio = new Date(producto.fecha_inicio_oferta);
      if (now < inicio) return false;
    }

    if (producto.fecha_fin_oferta) {
      const fin = new Date(producto.fecha_fin_oferta);
      if (now > fin) return false;
    }

    return true;
  }

  /**
   * Obtiene productos en oferta
   */
  async getProductosEnOferta(filtros: {
    page?: number;
    limit?: number;
    solo_vigentes?: boolean;
    tipo_id?: number | null;
    clase_id?: number | null;
    precio_min?: number | null;
    precio_max?: number | null;
  } = {}): Promise<RespuestaPaginada<ProductoCatalogo>> {
    // Usar el endpoint público en lugar del protegido
    const response = await this.getProductos({
      page: filtros.page,
      limit: filtros.limit,
      tipo_id: filtros.tipo_id || undefined,
      clase_id: filtros.clase_id || undefined,
      precio_min: filtros.precio_min || undefined,
      precio_max: filtros.precio_max || undefined,
      solo_disponibles: true
    });

    // Filtrar solo productos en oferta
    const productosEnOferta = response.productos.filter(p =>
      p.en_oferta &&
      (!filtros.solo_vigentes || this.isOfertaVigente(p))
    );

    return {
      productos: productosEnOferta,
      items: productosEnOferta,
      total: productosEnOferta.length,
      page: response.page,
      limit: response.limit,
      pages: Math.ceil(productosEnOferta.length / (response.limit || 20)),
      total_pages: Math.ceil(productosEnOferta.length / (response.limit || 20)),
      has_next: false,
      has_prev: response.page > 1
    };
  }
}

export const catalogAPI = new CatalogAPI();