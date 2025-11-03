import Cookies from 'js-cookie';
import { API_BASE_URL } from '../../config/env';

// ========================
// Enums
// ========================

export type EstadoDevolucion =
  | 'CREADO'
  | 'VALIDADO'
  | 'AUTORIZADO'
  | 'APROBADO'
  | 'RECHAZADO'
  | 'COMPLETADO';

export type MotivoDevolucion =
  | 'PRODUCTO_DEFECTUOSO'
  | 'TALLA_INCORRECTA'
  | 'COLOR_INCORRECTO'
  | 'NO_ES_LO_ESPERADO'
  | 'LLEGO_DANIADO'
  | 'ENVIO_INCORRECTO'
  | 'CAMBIO_DE_OPINION'
  | 'DUPLICADO'
  | 'OTRO';

export type MetodoReembolso =
  | 'EFECTIVO'
  | 'CREDITO_TIENDA'
  | 'TRANSFERENCIA_BANCARIA'
  | 'TARJETA_CREDITO'
  | 'CAMBIO_PRODUCTO';

export type EstadoProductoDevuelto =
  | 'NUEVO'
  | 'EXCELENTE'
  | 'BUENO'
  | 'REGULAR'
  | 'MALO'
  | 'DANADO';

// ========================
// Interfaces
// ========================

export interface DetalleDevolucion {
  id?: number;
  producto_id: number;
  producto_nombre?: string;
  producto_codigo?: string;
  cantidad: number;
  precio_unitario: number;
  subtotal: number;
  estado_producto: EstadoProductoDevuelto;
  observaciones?: string;
  monto_reembolso_ajustado?: number;
}

export interface Devolucion {
  id?: number;
  numero_devolucion?: string;
  venta_id: number;
  venta_numero?: string;
  cliente_id: number;
  cliente_nombre?: string;
  sucursal_id: number;
  sucursal_nombre?: string;
  usuario_registra_id: number;
  usuario_registra_nombre?: string;
  fecha_devolucion?: string;
  estado: EstadoDevolucion;
  motivo_devolucion: MotivoDevolucion;
  metodo_reembolso: MetodoReembolso;
  descripcion_motivo?: string;
  total: number;
  subtotal?: number;
  total_descuento?: number;
  total_impuesto?: number;
  observaciones?: string;
  evidencias_urls?: string[];
  procesado_inventario?: boolean;
  procesado_reembolso?: boolean;
  fecha_validacion?: string;
  usuario_valida_id?: number;
  usuario_valida_nombre?: string;
  fecha_autorizacion?: string;
  usuario_autoriza_id?: number;
  usuario_autoriza_nombre?: string;
  fecha_aprobacion?: string;
  usuario_aprueba_id?: number;
  usuario_aprueba_nombre?: string;
  fecha_rechazo?: string;
  usuario_rechaza_id?: number;
  usuario_rechaza_nombre?: string;
  motivo_rechazo?: string;
  created_at?: string;
  updated_at?: string;
  detalles?: DetalleDevolucion[];
}

export interface DevolucionCompleta extends Devolucion {
  detalles: DetalleDevolucion[];
}

export interface BackendDevolucionCompletaResponse {
  devolucion: Devolucion;
  detalles: DetalleDevolucion[];
}

// ========================
// Request DTOs
// ========================

export interface DevolucionCreate {
  venta_id: number;
  cliente_id: number;
  usuario_registra_id: number;
  sucursal_id: number;
  motivo_devolucion: MotivoDevolucion;
  metodo_reembolso: MetodoReembolso;
  descripcion_motivo?: string;
  observaciones?: string;
  detalles: Array<{
    venta_detalle_id: number;
    producto_id: number;
    descripcion_producto: string;
    cantidad: number;
    precio_unitario: number;
    estado_producto: EstadoProductoDevuelto;
    observaciones?: string;
  }>;
}

export interface DevolucionUpdate {
  motivo?: MotivoDevolucion;
  metodo_reembolso?: MetodoReembolso;
  descripcion?: string;
  observaciones?: string;
  detalles?: Omit<DetalleDevolucion, 'id' | 'producto_nombre' | 'producto_codigo' | 'subtotal'>[];
}

export interface DevolucionValidar {
  observaciones?: string;
}

export interface DevolucionAutorizar {
  observaciones?: string;
}

export interface DevolucionAprobar {
  observaciones?: string;
}

export interface DevolucionRechazar {
  motivo_rechazo: string;
  observaciones?: string;
}

export interface EvidenciaCreate {
  url: string;
}

export interface EvidenciaDelete {
  url: string;
}

// ========================
// Response DTOs
// ========================

export interface PaginationInfo {
  page: number;
  limit: number;
  total: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface DevolucionPaginatedResponse {
  devoluciones: Devolucion[];
  pagination: PaginationInfo;
}

export interface BackendDevolucionPaginatedResponse {
  items: Devolucion[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface DevolucionStatusResponse {
  success: boolean;
  message: string;
}

// ========================
// Filter Params
// ========================

export interface DevolucionListParams {
  page?: number;
  limit?: number;
  search?: string;
  estado?: EstadoDevolucion;
  motivo?: MotivoDevolucion;
  metodo_reembolso?: MetodoReembolso;
  cliente_id?: number;
  usuario_registra_id?: number;
  sucursal_id?: number;
  venta_id?: number;
}

// ========================
// Helper Interfaces
// ========================

export interface Venta {
  id: number;
  numero_venta: string;
  cliente_id: number;
  cliente_nombre?: string;
  fecha_venta: string;
  total: number;
}

export interface Producto {
  id: number;
  nombre: string;
  codigo?: string;
  precio: number;
  stock_disponible: number;
}

// ========================
// API Class
// ========================

class DevolucionesAPI {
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

  // ========================
  // CRUD Operations
  // ========================

  /**
   * Get paginated devoluciones with filters
   */
  async getDevoluciones(params?: DevolucionListParams): Promise<DevolucionPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.estado) searchParams.set('estado', params.estado.toLowerCase());
    if (params?.motivo) searchParams.set('motivo', params.motivo.toLowerCase());
    if (params?.metodo_reembolso) searchParams.set('metodo_reembolso', params.metodo_reembolso.toLowerCase());
    if (params?.cliente_id) searchParams.set('cliente_id', params.cliente_id.toString());
    if (params?.usuario_registra_id) searchParams.set('usuario_registra_id', params.usuario_registra_id.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.venta_id) searchParams.set('venta_id', params.venta_id.toString());

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendDevolucionPaginatedResponse>(
      `/devoluciones/${query ? `?${query}` : ''}`
    );

    // Transform backend response to frontend format
    return {
      devoluciones: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado?.toUpperCase() as EstadoDevolucion,
        motivo: item.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
        metodo_reembolso: item.metodo_reembolso?.toUpperCase() as MetodoReembolso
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

  /**
   * Get devolucion by ID with details
   */
  async getDevolucion(id: number): Promise<DevolucionCompleta> {
    const backendResponse = await this.request<any>(`/devoluciones/${id}`);

    // Transform backend response to frontend format
    // La respuesta es un objeto plano con todos los campos + detalles
    const { detalles, ...devolucionFields } = backendResponse;

    return {
      ...devolucionFields,
      estado: devolucionFields.estado?.toUpperCase() as EstadoDevolucion,
      motivo: devolucionFields.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: devolucionFields.metodo_reembolso?.toUpperCase() as MetodoReembolso,
      detalles: detalles?.map((detalle: any) => ({
        ...detalle,
        estado_producto: detalle.estado_producto?.toUpperCase() as EstadoProductoDevuelto
      })) || []
    };
  }

  /**
   * Create new devolucion
   */
  async createDevolucion(devolucionData: DevolucionCreate): Promise<DevolucionCompleta> {
    // Transform data to match backend expectations (lowercase enums)
    const backendData = {
      venta_id: devolucionData.venta_id,
      cliente_id: devolucionData.cliente_id,
      usuario_registra_id: devolucionData.usuario_registra_id,
      sucursal_id: devolucionData.sucursal_id,
      motivo_devolucion: devolucionData.motivo_devolucion.toLowerCase(),
      metodo_reembolso: devolucionData.metodo_reembolso.toLowerCase(),
      descripcion_motivo: devolucionData.descripcion_motivo,
      observaciones: devolucionData.observaciones,
      detalles: devolucionData.detalles.map(detalle => ({
        venta_detalle_id: detalle.venta_detalle_id,
        producto_id: detalle.producto_id,
        descripcion_producto: detalle.descripcion_producto,
        cantidad: detalle.cantidad,
        precio_unitario: detalle.precio_unitario,
        estado_producto: detalle.estado_producto.toLowerCase(),
        observaciones: detalle.observaciones,
        monto_reembolso_ajustado: detalle.monto_reembolso_ajustado
      }))
    };

    try {
      // El backend devuelve DevolucionWithDetallesResponse que es un objeto plano
      const result = await this.request<any>('/devoluciones/', {
        method: 'POST',
        body: JSON.stringify(backendData),
      });

      // Transform response back to frontend format
      // La respuesta es un objeto plano con todos los campos + detalles
      const { detalles, ...devolucionFields } = result;

      return {
        ...devolucionFields,
        estado: devolucionFields.estado?.toUpperCase() as EstadoDevolucion,
        motivo: devolucionFields.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
        metodo_reembolso: devolucionFields.metodo_reembolso?.toUpperCase() as MetodoReembolso,
        detalles: detalles?.map((detalle: any) => ({
          ...detalle,
          estado_producto: detalle.estado_producto?.toUpperCase() as EstadoProductoDevuelto
        })) || []
      };
    } catch (error) {
      console.error('Error creating devolucion:', error);
      throw error;
    }
  }

  /**
   * Update devolucion (only in CREADO state)
   */
  async updateDevolucion(id: number, devolucionData: DevolucionUpdate): Promise<Devolucion> {
    // Transform data to match backend expectations
    const backendData = {
      ...devolucionData,
      ...(devolucionData.motivo && { motivo_devolucion: devolucionData.motivo.toLowerCase() }),
      ...(devolucionData.metodo_reembolso && { metodo_reembolso: devolucionData.metodo_reembolso.toLowerCase() }),
      ...(devolucionData.detalles && {
        detalles: devolucionData.detalles.map(detalle => ({
          ...detalle,
          estado_producto: detalle.estado_producto.toLowerCase()
        }))
      })
    };

    const result = await this.request<Devolucion>(`/devoluciones/${id}`, {
      method: 'PUT',
      body: JSON.stringify(backendData),
    });

    // Transform response
    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  /**
   * Delete devolucion (soft delete)
   */
  async deleteDevolucion(id: number): Promise<DevolucionStatusResponse> {
    return await this.request<DevolucionStatusResponse>(`/devoluciones/${id}`, {
      method: 'DELETE',
    });
  }

  // ========================
  // State Transitions
  // ========================

  /**
   * Validate devolucion (CREADO → VALIDADO)
   */
  async validarDevolucion(id: number, data?: DevolucionValidar): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${id}/validar`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  /**
   * Authorize devolucion (VALIDADO → AUTORIZADO)
   */
  async autorizarDevolucion(id: number, data?: DevolucionAutorizar): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${id}/autorizar`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  /**
   * Approve devolucion (AUTORIZADO → APROBADO)
   * This processes inventory and refund automatically
   */
  async aprobarDevolucion(id: number, data?: DevolucionAprobar): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${id}/aprobar`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  /**
   * Reject devolucion
   */
  async rechazarDevolucion(id: number, data: DevolucionRechazar): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${id}/rechazar`, {
      method: 'POST',
      body: JSON.stringify(data),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  // ========================
  // Pending Queues
  // ========================

  /**
   * Get devoluciones pending validation
   */
  async getPendientesValidacion(params?: Omit<DevolucionListParams, 'estado'>): Promise<DevolucionPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendDevolucionPaginatedResponse>(
      `/devoluciones/pendientes-validacion${query ? `?${query}` : ''}`
    );

    return {
      devoluciones: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado?.toUpperCase() as EstadoDevolucion,
        motivo: item.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
        metodo_reembolso: item.metodo_reembolso?.toUpperCase() as MetodoReembolso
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

  /**
   * Get devoluciones pending authorization
   */
  async getPendientesAutorizacion(params?: Omit<DevolucionListParams, 'estado'>): Promise<DevolucionPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendDevolucionPaginatedResponse>(
      `/devoluciones/pendientes-autorizacion${query ? `?${query}` : ''}`
    );

    return {
      devoluciones: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado?.toUpperCase() as EstadoDevolucion,
        motivo: item.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
        metodo_reembolso: item.metodo_reembolso?.toUpperCase() as MetodoReembolso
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

  /**
   * Get devoluciones pending approval
   */
  async getPendientesAprobacion(params?: Omit<DevolucionListParams, 'estado'>): Promise<DevolucionPaginatedResponse> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());

    const query = searchParams.toString();
    const backendResponse = await this.request<BackendDevolucionPaginatedResponse>(
      `/devoluciones/pendientes-aprobacion${query ? `?${query}` : ''}`
    );

    return {
      devoluciones: backendResponse.items.map(item => ({
        ...item,
        estado: item.estado?.toUpperCase() as EstadoDevolucion,
        motivo: item.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
        metodo_reembolso: item.metodo_reembolso?.toUpperCase() as MetodoReembolso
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

  // ========================
  // Evidence Management
  // ========================

  /**
   * Add evidence (MinIO URL) to devolucion
   */
  async agregarEvidencia(devolucionId: number, evidencia: EvidenciaCreate): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${devolucionId}/evidencias`, {
      method: 'POST',
      body: JSON.stringify(evidencia),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  /**
   * Remove evidence from devolucion
   */
  async removerEvidencia(devolucionId: number, evidencia: EvidenciaDelete): Promise<Devolucion> {
    const result = await this.request<Devolucion>(`/devoluciones/${devolucionId}/evidencias`, {
      method: 'DELETE',
      body: JSON.stringify(evidencia),
    });

    return {
      ...result,
      estado: result.estado?.toUpperCase() as EstadoDevolucion,
      motivo: result.motivo_devolucion?.toUpperCase() as MotivoDevolucion,
      metodo_reembolso: result.metodo_reembolso?.toUpperCase() as MetodoReembolso
    };
  }

  // ========================
  // Helper Methods
  // ========================

  /**
   * Search ventas by number or client
   */
  async searchVentas(search: string): Promise<Venta[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '20');
    // Allow returns for any venta except anuladas
    // No state filter - backend will handle it

    interface BackendVentaResponse {
      items: any[];
      total: number;
      page: number;
      limit: number;
      pages: number;
      has_next: boolean;
      has_prev: boolean;
    }

    try {
      const url = `/ventas/?${searchParams.toString()}`;
      console.log('🌐 Calling API:', url);

      const backendResponse = await this.request<BackendVentaResponse>(url);

      console.log('📦 Backend response (full):', JSON.stringify(backendResponse, null, 2));
      console.log('📦 Backend response.items:', backendResponse.items);
      console.log('📦 Backend response keys:', Object.keys(backendResponse));

      if (!backendResponse.items || backendResponse.items.length === 0) {
        console.log('⚠️ No se encontraron ventas');
        console.log('⚠️ items is:', backendResponse.items);
        console.log('⚠️ typeof items:', typeof backendResponse.items);
        return [];
      }

      // Filter out anuladas on frontend
      const validVentas = backendResponse.items.filter(
        venta => venta.estado?.toLowerCase() !== 'anulado'
      );

      console.log(`✅ ${validVentas.length} ventas válidas de ${backendResponse.items.length} total`);

      return validVentas.map(venta => ({
        id: venta.id,
        numero_venta: venta.numero_venta,
        cliente_id: venta.cliente_id,
        cliente_nombre: venta.cliente_nombre,
        fecha_venta: venta.fecha_venta,
        total: venta.total
      }));
    } catch (error) {
      console.error('❌ Error searching ventas:', error);
      throw error;
    }
  }

  /**
   * Get venta details for creating devolucion
   */
  async getVentaDetalles(ventaId: number): Promise<any> {
    return await this.request<any>(`/ventas/${ventaId}/completa`);
  }

  /**
   * Search productos
   */
  async searchProductos(search: string): Promise<Producto[]> {
    const searchParams = new URLSearchParams();
    searchParams.set('search', search);
    searchParams.set('limit', '10');

    interface BackendProductoResponse {
      items?: any[];
      productos?: any[];
    }

    const backendResponse = await this.request<BackendProductoResponse>(
      `/productos/?${searchParams.toString()}`
    );

    const productos = backendResponse.items || backendResponse.productos || [];

    return productos.map((producto: any) => ({
      id: producto.id,
      nombre: producto.nombre,
      codigo: producto.codigo,
      precio: parseFloat(producto.precio_unitario || producto.precio || 0),
      stock_disponible: producto.saldo || producto.stock_disponible || 0
    }));
  }

  /**
   * Get available motivos de devolucion
   */
  getMotivosDevoluciones(): { value: MotivoDevolucion; label: string }[] {
    return [
      { value: 'PRODUCTO_DEFECTUOSO', label: 'Producto Defectuoso' },
      { value: 'TALLA_INCORRECTA', label: 'Talla Incorrecta' },
      { value: 'COLOR_INCORRECTO', label: 'Color Incorrecto' },
      { value: 'NO_ES_LO_ESPERADO', label: 'No es lo Esperado' },
      { value: 'LLEGO_DANIADO', label: 'Llegó Dañado' },
      { value: 'ENVIO_INCORRECTO', label: 'Envío Incorrecto' },
      { value: 'CAMBIO_DE_OPINION', label: 'Cambio de Opinión' },
      { value: 'DUPLICADO', label: 'Duplicado' },
      { value: 'OTRO', label: 'Otro' }
    ];
  }

  /**
   * Get available metodos de reembolso
   */
  getMetodosReembolso(): { value: MetodoReembolso; label: string }[] {
    return [
      { value: 'EFECTIVO', label: 'Efectivo' },
      { value: 'CREDITO_TIENDA', label: 'Crédito en Tienda' },
      { value: 'TRANSFERENCIA_BANCARIA', label: 'Transferencia Bancaria' },
      { value: 'TARJETA_CREDITO', label: 'Tarjeta de Crédito' },
      { value: 'CAMBIO_PRODUCTO', label: 'Cambio de Producto' }
    ];
  }

  /**
   * Get available estados de producto devuelto
   */
  getEstadosProducto(): { value: EstadoProductoDevuelto; label: string }[] {
    return [
      { value: 'NUEVO', label: 'Nuevo' },
      { value: 'EXCELENTE', label: 'Excelente' },
      { value: 'BUENO', label: 'Bueno' },
      { value: 'REGULAR', label: 'Regular' },
      { value: 'MALO', label: 'Malo' },
      { value: 'DANADO', label: 'Dañado' }
    ];
  }
}

export const devolucionesAPI = new DevolucionesAPI();
