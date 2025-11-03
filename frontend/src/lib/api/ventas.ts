import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

export interface DetalleVenta {
  id?: number;
  producto_id: number;
  descripcion_producto: string;
  cantidad: number;
  precio_unitario: number;
  porcentaje_descuento: number;
  valor_descuento: number;
  subtotal_antes_impuesto: number;
  valor_impuesto: number;
  subtotal_item: number;
}

export type OrigenVenta = 'ONLINE' | 'PRESENCIAL' | 'TELEFONO';

export interface Venta {
  id?: number;
  numero_venta?: string;
  cliente_id: number;
  cliente_nombre?: string;
  vendedor_id: number;
  vendedor_nombre?: string;
  sucursal_id: number;
  sucursal_nombre?: string;
  caja_id?: number;
  caja_nombre?: string;
  pedido_id?: number;
  fecha_venta?: string;
  estado: 'CREADO' | 'VALIDADO' | 'AUTORIZADO' | 'EN_CAMINO' | 'ENTREGADO' | 'CERRADO' | 'ANULADO';
  tipo_venta: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  origen_venta: OrigenVenta;
  porcentaje_impuesto?: number;
  subtotal?: number;
  total_descuento?: number;
  total_impuesto?: number;
  total: number;
  observaciones?: string;
  detalles?: DetalleVenta[];
  procesado_inventario?: boolean;
  procesado_caja?: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface VentaCompleta extends Venta {
  detalles: DetalleVenta[];
}

export interface BackendVentaCompletaResponse {
  venta: Venta;
  detalles: DetalleVenta[];
}

// Frontend uses uppercase, API converts to lowercase for backend
export interface VentaCreate {
  cliente_id: number;
  vendedor_id: number;
  sucursal_id: number;
  caja_id: number;
  tipo_venta: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto: number;
  observaciones?: string;
}

export interface VentaCreateWithDetalles {
  cliente_id: number;
  vendedor_id: number;
  sucursal_id: number;
  caja_id: number;
  tipo_venta: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto: number;
  observaciones?: string;
  detalles: Omit<DetalleVenta, 'id' | 'valor_descuento' | 'subtotal_antes_impuesto' | 'valor_impuesto' | 'subtotal_item'>[];
}

export interface VentaUpdate {
  cliente_id?: number;
  tipo_venta?: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  porcentaje_impuesto?: number;
  observaciones?: string;
  detalles?: Omit<DetalleVenta, 'id' | 'valor_descuento' | 'subtotal_antes_impuesto' | 'valor_impuesto' | 'subtotal_item'>[];
}

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface VentaPaginatedResponse {
  ventas: Venta[];
  pagination: PaginationInfo;
}

export interface BackendVentaPaginatedResponse {
  items: Venta[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface VentaStatusResponse {
  success: boolean;
  message: string;
}

export interface VentaListParams {
  page?: number;
  limit?: number;
  search?: string;
  estado?: 'CREADO' | 'VALIDADO' | 'AUTORIZADO' | 'EN_CAMINO' | 'ENTREGADO' | 'CERRADO' | 'ANULADO';
  tipo_venta?: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA';
  origen_venta?: OrigenVenta;
  cliente_id?: number;
  vendedor_id?: number;
  fecha_desde?: string;
  fecha_hasta?: string;
  order_by?: string;
  order_direction?: 'asc' | 'desc';
}

export interface Cliente {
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

class VentasAPI {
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

  // Get paginated ventas
  async getVentas(params?: VentaListParams): Promise<VentaPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.estado) searchParams.set('estado', params.estado.toLowerCase());
    if (params?.tipo_venta) searchParams.set('tipo_venta', params.tipo_venta.toLowerCase());
    if (params?.origen_venta) searchParams.set('origen_venta', params.origen_venta);
    if (params?.cliente_id) searchParams.set('cliente_id', params.cliente_id.toString());
    if (params?.vendedor_id) searchParams.set('vendedor_id', params.vendedor_id.toString());
    if (params?.fecha_desde) searchParams.set('fecha_desde', params.fecha_desde);
    if (params?.fecha_hasta) searchParams.set('fecha_hasta', params.fecha_hasta);
    if (params?.order_by) searchParams.set('sort_by', params.order_by);
    if (params?.order_direction) searchParams.set('order', params.order_direction);

    // Add default parameters that backend expects
    searchParams.set('include_deleted', 'false');

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendVentaPaginatedResponse>(`/ventas/${query ? `?${query}` : ''}`);

    // Transform backend response to frontend format
    return {
      ventas: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado.toUpperCase() as any,
        tipo_venta: item.tipo_venta.toUpperCase() as any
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

  // Get venta by ID
  async getVenta(id: number): Promise<Venta> {
    return await this.request<Venta>(`/ventas/${id}`);
  }

  // Get venta completa with details
  async getVentaCompleta(id: number): Promise<VentaCompleta> {
    const backendResponse = await this.request<BackendVentaCompletaResponse>(`/ventas/${id}/completa`);

    // Transform backend response to frontend format
    return {
      ...backendResponse.venta,
      estado: backendResponse.venta.estado.toUpperCase() as any,
      tipo_venta: backendResponse.venta.tipo_venta.toUpperCase() as any,
      detalles: backendResponse.detalles
    };
  }

  // Create venta
  async createVenta(ventaData: VentaCreate): Promise<Venta> {
    // Transform data to match backend expectations
    const backendVentaData = {
      ...ventaData,
      tipo_venta: ventaData.tipo_venta.toLowerCase() // Convert to lowercase
    };

    try {
      const result = await this.request<Venta>('/ventas/', {
        method: 'POST',
        body: JSON.stringify(backendVentaData),
      });
      return result;
    } catch (error) {
      console.error('Error creating venta:', error);
      throw error;
    }
  }

  // Create venta with detalles
  async createVentaWithDetalles(ventaData: VentaCreateWithDetalles): Promise<Venta> {
    try {
      // 1. Create venta without detalles
      const { detalles, ...ventaCreateData } = ventaData;
      const venta = await this.createVenta(ventaCreateData);

      // 2. Add each detalle
      for (const detalle of detalles) {
        await this.request(`/ventas/${venta.id}/detalles`, {
          method: 'POST',
          body: JSON.stringify(detalle),
        });
      }

      return venta;
    } catch (error) {
      console.error('Error creating venta with detalles:', error);
      throw error;
    }
  }

  // Update venta (only CREADO state)
  async updateVenta(id: number, ventaData: VentaUpdate): Promise<Venta> {
    // Transform data to match backend expectations
    const backendVentaData = {
      ...ventaData,
      ...(ventaData.tipo_venta && { tipo_venta: ventaData.tipo_venta.toLowerCase() })
    };

    return await this.request<Venta>(`/ventas/${id}`, {
      method: 'PUT',
      body: JSON.stringify(backendVentaData),
    });
  }

  // Validar venta
  async validarVenta(id: number): Promise<VentaStatusResponse> {
    return await this.request<VentaStatusResponse>(`/ventas/${id}/validar`, {
      method: 'POST',
      body: JSON.stringify({
        validar_stock: true,
        procesar_inventario: true,
        observaciones: null
      }),
    });
  }

  // Autorizar venta
  async autorizarVenta(id: number): Promise<VentaStatusResponse> {
    return await this.request<VentaStatusResponse>(`/ventas/${id}/autorizar`, {
      method: 'POST',
      body: JSON.stringify({
        procesar_caja: true,
        observaciones: null
      }),
    });
  }

  // Anular venta
  async anularVenta(id: number): Promise<VentaStatusResponse> {
    return await this.request<VentaStatusResponse>(`/ventas/${id}/anular`, {
      method: 'POST',
      body: JSON.stringify({
        observaciones: null
      }),
    });
  }

  // Change status (EN_CAMINO, ENTREGADO, CERRADO)
  async cambiarEstado(id: number, estado: string): Promise<VentaStatusResponse> {
    return await this.request<VentaStatusResponse>(`/ventas/${id}/estado`, {
      method: 'POST',
      body: JSON.stringify({
        estado: estado.toLowerCase(),
        observaciones: null
      }),
    });
  }

  // Get ventas by estado
  async getVentasByEstado(estado: string, params?: Omit<VentaListParams, 'estado'>): Promise<VentaPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<VentaPaginatedResponse>(`/ventas/estado/${estado}${query ? `?${query}` : ''}`);
  }

  // Get pending validation
  async getPendientesValidacion(params?: Omit<VentaListParams, 'estado'>): Promise<VentaPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendVentaPaginatedResponse>(`/ventas/pendientes/validacion${query ? `?${query}` : ''}`);

    return {
      ventas: backendResponse.items,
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

  // Get pending authorization
  async getPendientesAutorizacion(params?: Omit<VentaListParams, 'estado'>): Promise<VentaPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);

    const query = searchParams.toString();
    return await this.request<VentaPaginatedResponse>(`/ventas/pendientes/autorizacion${query ? `?${query}` : ''}`);
  }

  // Get tipos de venta disponibles
  async getTiposVenta(): Promise<string[]> {
    return await this.request<string[]>('/ventas/tipos/tipos-venta');
  }

  // Get estados disponibles
  async getEstados(): Promise<string[]> {
    return await this.request<string[]>('/ventas/tipos/estados');
  }

  // Search clientes
  async searchClientes(search: string): Promise<Cliente[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '10');

    interface BackendCliente {
      id: number;
      nombres: string;
      apellidos: string;
      nombre_completo: string;
      email?: string;
      telefono: string;
      nit?: string;
      dpi?: string;
    }

    interface BackendClienteResponse {
      items: BackendCliente[];
      total: number;
      page: number;
      limit: number;
      pages: number;
      has_next: boolean;
      has_prev: boolean;
    }

    const backendResponse = await this.request<any>(`/clientes/?${searchParams.toString()}`);

    // Handle different response structures
    let clientes: BackendCliente[] = [];

    if (Array.isArray(backendResponse)) {
      // Direct array response
      clientes = backendResponse;
    } else if (backendResponse.items && Array.isArray(backendResponse.items)) {
      // Paginated response
      clientes = backendResponse.items;
    } else if (backendResponse.clientes && Array.isArray(backendResponse.clientes)) {
      // Alternative structure
      clientes = backendResponse.clientes;
    } else {
      console.error('Unexpected clientes response structure:', backendResponse);
      return [];
    }

    // Transform backend response to frontend format
    return clientes.map(cliente => ({
      id: cliente.id,
      nombre: cliente.nombre_completo,
      identificacion: cliente.nit || cliente.dpi || 'Sin identificación',
      email: cliente.email,
      telefono: cliente.telefono
    }));
  }

  // Search productos
  async searchProductos(search: string): Promise<Producto[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '10');
    searchParams.set('saldo_min', '1'); // Only products with stock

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
      .filter(producto => producto.is_status && producto.saldo > 0) // Only active products with stock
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

  // Generate PDF for venta
  async generateVentaPDF(ventaId: number): Promise<Blob> {
    const url = `${API_BASE_URL}/ventas/${ventaId}/pdf`;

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

  // Get ventas online pendientes
  async getVentasOnlinePendientes(page = 1, limit = 20): Promise<VentaPaginatedResponse> {
    const searchParams = new URLSearchParams();
    searchParams.set('page', page.toString());
    searchParams.set('limit', limit.toString());

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendVentaPaginatedResponse>(`/ventas/online/pendientes?${query}`);

    // Transform backend response to frontend format
    return {
      ventas: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado.toUpperCase() as any,
        tipo_venta: item.tipo_venta.toUpperCase() as any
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
}

export const ventasAPI = new VentasAPI();
