import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface DetalleCompra {
  id?: number;
  producto_id: number;
  descripcion_producto: string;
  cantidad: number;
  costo_unitario: number;
  porcentaje_descuento: number;
  valor_descuento: number;
  subtotal_antes_impuesto: number;
  valor_impuesto: number;
  subtotal_item: number;
}

export interface Compra {
  id?: number;
  numero_compra?: string;
  proveedor_id: number;
  proveedor_nombre?: string;
  comprador_id: number;
  comprador_nombre?: string;
  sucursal_id: number;
  sucursal_nombre?: string;
  caja_id?: number;
  caja_nombre?: string;
  fecha_compra?: string;
  estado: 'CREADO' | 'VALIDADO' | 'AUTORIZADO' | 'RECIBIDO' | 'CERRADO' | 'ANULADO';
  tipo_compra: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto?: number;
  subtotal?: number;
  total_descuento?: number;
  total_impuesto?: number;
  total: number;
  observaciones?: string;
  detalles?: DetalleCompra[];
  procesado_inventario?: boolean;
  procesado_caja?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface CompraCompleta extends Compra {
  detalles: DetalleCompra[];
}

export interface BackendCompraCompletaResponse {
  compra: Compra;
  detalles: DetalleCompra[];
}

// Frontend uses uppercase, API converts to lowercase for backend
export interface CompraCreate {
  proveedor_id: number;
  comprador_id: number;
  sucursal_id: number;
  caja_id: number;
  tipo_compra: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto: number;
  observaciones?: string;
}

export interface CompraCreateWithDetalles {
  proveedor_id: number;
  comprador_id: number;
  sucursal_id: number;
  caja_id: number;
  tipo_compra: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto: number;
  observaciones?: string;
  detalles: Omit<DetalleCompra, 'id' | 'valor_descuento' | 'subtotal_antes_impuesto' | 'valor_impuesto' | 'subtotal_item'>[];
}

export interface CompraUpdate {
  proveedor_id?: number;
  tipo_compra?: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto?: number;
  observaciones?: string;
  detalles?: Omit<DetalleCompra, 'id' | 'valor_descuento' | 'subtotal_antes_impuesto' | 'valor_impuesto' | 'subtotal_item'>[];
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CompraPaginatedResponse {
  compras: Compra[];
  pagination: PaginationInfo;
}

export interface BackendCompraPaginatedResponse {
  items: Compra[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface CompraStatusResponse {
  success: boolean;
  message: string;
}

export interface CompraListParams {
  page?: number;
  limit?: number;
  search?: string;
  estado?: 'CREADO' | 'VALIDADO' | 'AUTORIZADO' | 'RECIBIDO' | 'CERRADO' | 'ANULADO';
  tipo_compra?: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  proveedor_id?: number;
  comprador_id?: number;
  fecha_desde?: string;
  fecha_hasta?: string;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

export interface Proveedor {
  id: number;
  nombre: string;
  identificacion: string;
  email?: string;
  telefono?: string;
}

export interface Producto {
  id: number;
  nombre: string;
  codigo?: string;
  precio: number;
  stock_disponible: number;
}

export interface CajaUsuario {
  id: number;
  nombre: string;
  sucursal_id: number;
  sucursal_nombre: string;
  es_principal: boolean;
}

class ComprasAPI {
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

    const accessToken = Cookies.get('access_token');
    if (accessToken) {
      if (!config.headers) {
        config.headers = {};
      }
      (config.headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(url, config);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));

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

  // Get paginated compras
  async getCompras(params?: CompraListParams): Promise<CompraPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.estado) searchParams.set('estado', params.estado.toLowerCase());
    if (params?.tipo_compra) searchParams.set('tipo_compra', params.tipo_compra.toLowerCase());
    if (params?.proveedor_id) searchParams.set('proveedor_id', params.proveedor_id.toString());
    if (params?.comprador_id) searchParams.set('comprador_id', params.comprador_id.toString());
    if (params?.fecha_desde) searchParams.set('fecha_desde', params.fecha_desde);
    if (params?.fecha_hasta) searchParams.set('fecha_hasta', params.fecha_hasta);
    if (params?.order_by) searchParams.set('sort_by', params.order_by);
    if (params?.order_direction) searchParams.set('order', params.order_direction);

    // Add default parameters that backend expects
    searchParams.set('include_deleted', 'false');

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendCompraPaginatedResponse>(`/compras/${query ? `?${query}` : ''}`);

    // Transform backend response to frontend format
    return {
      compras: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado.toUpperCase() as any,
        tipo_compra: item.tipo_compra.toUpperCase() as any
      })),
      pagination: {
        page: backendResponse.page,
        limit: backendResponse.limit,
        total: backendResponse.total,
        total_pages: backendResponse.pages,
        has_next: backendResponse.has_next,
        has_prev: backendResponse.has_prev
      }
    };
  }

  // Get compra by ID
  async getCompra(id: number): Promise<Compra> {
    return await this.request<Compra>(`/compras/${id}`);
  }

  // Get compra completa with details
  async getCompraCompleta(id: number): Promise<CompraCompleta> {
    const backendResponse = await this.request<BackendCompraCompletaResponse>(`/compras/${id}/completa`);

    // Transform backend response to frontend format
    return {
      ...backendResponse.compra,
      estado: backendResponse.compra.estado.toUpperCase() as any,
      tipo_compra: backendResponse.compra.tipo_compra.toUpperCase() as any,
      detalles: backendResponse.detalles
    };
  }

  // Create compra
  async createCompra(compraData: CompraCreate): Promise<Compra> {
    // Transform data to match backend expectations
    const backendCompraData = {
      ...compraData,
      tipo_compra: compraData.tipo_compra.toLowerCase() // Convert to lowercase
    };

    try {
      const result = await this.request<Compra>('/compras/', {
        method: 'POST',
        body: JSON.stringify(backendCompraData),
      });
      return result;
    } catch (error) {
      console.error('Error creating compra:', error);
      throw error;
    }
  }

  // Create compra with detalles
  async createCompraWithDetalles(compraData: CompraCreateWithDetalles): Promise<Compra> {
    try {
      // 1. Create compra without detalles
      const { detalles, ...compraCreateData } = compraData;
      const compra = await this.createCompra(compraCreateData);

      // 2. Add each detalle
      for (const detalle of detalles) {
        await this.request(`/compras/${compra.id}/detalles`, {
          method: 'POST',
          body: JSON.stringify(detalle),
        });
      }

      return compra;
    } catch (error) {
      console.error('Error creating compra with detalles:', error);
      throw error;
    }
  }

  // Update compra (only CREADO state)
  async updateCompra(id: number, compraData: CompraUpdate): Promise<Compra> {
    // Transform data to match backend expectations
    const backendCompraData = {
      ...compraData,
      ...(compraData.tipo_compra && { tipo_compra: compraData.tipo_compra.toLowerCase() })
    };

    return await this.request<Compra>(`/compras/${id}`, {
      method: 'PUT',
      body: JSON.stringify(backendCompraData),
    });
  }

  // Validar compra
  async validarCompra(id: number): Promise<CompraStatusResponse> {
    return await this.request<CompraStatusResponse>(`/compras/${id}/validar`, {
      method: 'POST',
      body: JSON.stringify({
        validar_stock: true,
        procesar_inventario: true,
        observaciones: null
      }),
    });
  }

  // Autorizar compra
  async autorizarCompra(id: number): Promise<CompraStatusResponse> {
    return await this.request<CompraStatusResponse>(`/compras/${id}/autorizar`, {
      method: 'POST',
      body: JSON.stringify({
        procesar_caja: true,
        observaciones: null
      }),
    });
  }

  // Anular compra
  async anularCompra(id: number): Promise<CompraStatusResponse> {
    return await this.request<CompraStatusResponse>(`/compras/${id}/anular`, {
      method: 'POST',
      body: JSON.stringify({
        observaciones: null
      }),
    });
  }

  // Change status (RECIBIDO, CERRADO)
  async cambiarEstado(id: number, estado: string): Promise<CompraStatusResponse> {
    return await this.request<CompraStatusResponse>(`/compras/${id}/estado`, {
      method: 'POST',
      body: JSON.stringify({
        estado: estado.toLowerCase(),
        observaciones: null
      }),
    });
  }

  // Get compras by estado
  async getComprasByEstado(estado: string, params?: Omit<CompraListParams, 'estado'>): Promise<CompraPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<CompraPaginatedResponse>(`/compras/estado/${estado}${query ? `?${query}` : ''}`);
  }

  // Get pending validation
  async getPendientesValidacion(params?: Omit<CompraListParams, 'estado'>): Promise<CompraPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<CompraPaginatedResponse>(`/compras/pendientes/validacion${query ? `?${query}` : ''}`);
  }

  // Get pending authorization
  async getPendientesAutorizacion(params?: Omit<CompraListParams, 'estado'>): Promise<CompraPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<CompraPaginatedResponse>(`/compras/pendientes/autorizacion${query ? `?${query}` : ''}`);
  }

  // Get tipos de compra disponibles
  async getTiposCompra(): Promise<string[]> {
    return await this.request<string[]>('/compras/tipos/tipos-compra');
  }

  // Get estados disponibles
  async getEstados(): Promise<string[]> {
    return await this.request<string[]>('/compras/tipos/estados');
  }

  // Search proveedores
  async searchProveedores(search: string): Promise<Proveedor[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '10');

    interface BackendProveedor {
      id: number;
      nombre: string;
      ruc?: string;
      nit?: string;
      email?: string;
      telefono?: string;
      contacto_nombre?: string;
    }

    interface BackendProveedorResponse {
      items: BackendProveedor[];
      total: number;
      page: number;
      limit: number;
      pages: number;
      has_next: boolean;
      has_prev: boolean;
    }

    const backendResponse = await this.request<any>(`/proveedores/?${searchParams.toString()}`);

    // Handle different response structures
    let proveedores: BackendProveedor[] = [];

    if (Array.isArray(backendResponse)) {
      // Direct array response
      proveedores = backendResponse;
    } else if (backendResponse.items && Array.isArray(backendResponse.items)) {
      // Paginated response
      proveedores = backendResponse.items;
    } else if (backendResponse.proveedores && Array.isArray(backendResponse.proveedores)) {
      // Alternative structure
      proveedores = backendResponse.proveedores;
    } else {
      console.error('Unexpected proveedores response structure:', backendResponse);
      return [];
    }

    // Transform backend response to frontend format
    return proveedores.map(proveedor => ({
      id: proveedor.id,
      nombre: proveedor.nombre_comercial || proveedor.nombre_legal,
      identificacion: proveedor.nit || 'Sin identificación',
      email: proveedor.email,
      telefono: proveedor.telefono
    }));
  }

  // Search productos
  async searchProductos(search: string): Promise<Producto[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '10');

    interface BackendProducto {
      id: number;
      codigo: string;
      nombre: string;
      marca?: string;
      modelo?: string;
      precio_unitario: string; // Comes as string from backend
      saldo: number;
      is_status: boolean;
    }

    interface BackendProductoResponse {
      items: BackendProducto[];
      total: number;
      page: number;
      limit: number;
      pages: number;
      has_next: boolean;
      has_prev: boolean;
    }

    const backendResponse = await this.request<any>(`/productos/?${searchParams.toString()}`);

    // Handle different response structures
    let productos: BackendProducto[] = [];

    if (Array.isArray(backendResponse)) {
      // Direct array response
      productos = backendResponse;
    } else if (backendResponse.productos && Array.isArray(backendResponse.productos)) {
      // Productos API structure
      productos = backendResponse.productos;
    } else if (backendResponse.items && Array.isArray(backendResponse.items)) {
      // Alternative paginated response
      productos = backendResponse.items;
    } else {
      console.error('Unexpected productos response structure:', backendResponse);
      return [];
    }

    // Transform backend response to frontend format
    return productos
      .filter(producto => producto.is_status) // Only active products (no stock restriction for purchases)
      .map(producto => ({
        id: producto.id,
        nombre: producto.nombre,
        codigo: producto.codigo,
        precio: parseFloat(producto.precio_unitario),
        stock_disponible: producto.saldo
      }));
  }

  // Get caja del usuario
  async getCajaUsuario(usuarioId: number): Promise<CajaUsuario | null> {
    try {
      const result = await this.request<CajaUsuario>(`/cajas/usuario/${usuarioId}`);
      return result;
    } catch (error) {
      // If user has no caja assigned or other error, return null
      return null;
    }
  }

  // Generate PDF for compra
  async generateCompraPDF(compraId: number): Promise<Blob> {
    const url = `${API_BASE_URL}/compras/${compraId}/pdf`;

    const config: RequestInit = {
      method: 'GET',
      headers: {}
    };

    const accessToken = Cookies.get('access_token');
    if (accessToken) {
      (config.headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(url, config);

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Error generating PDF: ${response.status} - ${errorText}`);
      }

      return await response.blob();
    } catch (error) {
      if (error instanceof Error) {
        throw error;
      }
      throw new Error('An unexpected error occurred while generating PDF');
    }
  }
}

export const comprasAPI = new ComprasAPI();
