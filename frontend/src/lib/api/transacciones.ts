import Cookies from 'js-cookie';
import { v4 as uuidv4 } from 'uuid';
import { API_BASE_URL } from '../../config/env';

// Custom API Error class
export class ApiError extends Error {
  status: number;
  fieldErrors?: Record<string, string[]>;
  raw?: unknown;

  constructor(status: number, message: string, fieldErrors?: Record<string, string[]>, raw?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.fieldErrors = fieldErrors;
    this.raw = raw;
  }
}

// Enums matching backend
export type TipoTransaccion = 'ingreso' | 'egreso' | 'transferencia' | 'venta' | 'compra' | 'ajuste_inventario' | 'devolucion';
export type EstadoTransaccion = 'registrado' | 'confirmado' | 'anulado';
export type OrigenTransaccion = 'caja' | 'banco' | 'sistema';
export type ReferenciaTransaccion = 'pedido' | 'factura_compra' | 'factura_venta' | 'ajuste' | 'otro';
export type MonedaTransaccion = 'GTQ' | 'USD';
export type MovimientoInventario = 'ingreso' | 'egreso' | 'ninguno';

// Interfaces for Transaccion Detail
export interface TransaccionDetalle {
  id?: number;
  transaccion_id?: number;
  concepto: string;
  producto_id?: number;
  bodega_id?: number;
  movimiento_inventario: MovimientoInventario;
  cantidad: number;
  precio_unitario: number;
  subtotal: number;
  impuesto: number;
  total_linea: number;
  notas?: string;
  created_at?: string;
  updated_at?: string;
}

export interface TransaccionDetalleCreate {
  concepto: string;
  producto_id?: number;
  bodega_id?: number;
  movimiento_inventario: MovimientoInventario;
  cantidad: number;
  precio_unitario: number;
  subtotal: number;
  impuesto: number;
  total_linea: number;
  notas?: string;
}

// Main Transaccion interfaces
export interface Transaccion {
  id: number;
  numero_transaccion: string;
  tipo: TipoTransaccion;
  subtipo?: string;
  estado: EstadoTransaccion;
  origen: OrigenTransaccion;
  sucursal_id: number;
  caja_origen_id?: number;
  caja_destino_id?: number;
  cliente_id?: number;
  proveedor_id?: number;
  referencia_tipo?: ReferenciaTransaccion;
  referencia_id?: string;
  moneda: MonedaTransaccion;
  tipo_cambio?: number;
  monto_total: number;
  descripcion?: string;
  comprobante_url?: string;
  metadata?: Record<string, any>;
  fecha: string;
  is_reconciled: boolean;
  version: number;
  idempotency_key?: string;
  detalles: TransaccionDetalle[];
  created_at: string;
  updated_at?: string;
  deleted_at?: string;
  created_by?: number;
  updated_by?: number;
  deleted_by?: number;
}

export interface TransaccionCreate {
  tipo: TipoTransaccion;
  subtipo?: string;
  origen?: OrigenTransaccion;
  sucursal_id: number;
  caja_origen_id?: number;
  caja_destino_id?: number;
  cliente_id?: number;
  proveedor_id?: number;
  referencia_tipo?: ReferenciaTransaccion;
  referencia_id?: string;
  moneda?: MonedaTransaccion;
  tipo_cambio?: number;
  monto_total: number;
  descripcion?: string;
  comprobante_url?: string;
  metadata?: Record<string, any>;
  fecha?: string;
  detalles?: TransaccionDetalleCreate[];
  idempotency_key?: string;
}

export interface TransaccionUpdate {
  subtipo?: string;
  descripcion?: string;
  comprobante_url?: string;
  metadata?: Record<string, any>;
}

export interface TransaccionListItem {
  id: number;
  numero_transaccion: string;
  tipo: TipoTransaccion;
  estado: EstadoTransaccion;
  sucursal_id: number;
  caja_origen_id?: number;
  caja_destino_id?: number;
  cliente_id?: number;
  proveedor_id?: number;
  moneda: MonedaTransaccion;
  monto_total: number;
  fecha: string;
  created_at: string;
}

// Filter and pagination interfaces
export interface TransaccionFilters {
  search?: string;
  tipo?: TipoTransaccion;
  estado?: EstadoTransaccion;
  sucursal_id?: number;
  caja_id?: number;
  cliente_id?: number;
  proveedor_id?: number;
  fecha_desde?: string;
  fecha_hasta?: string;
  numero_transaccion?: string;
  referencia_tipo?: ReferenciaTransaccion;
  referencia_id?: string;
  moneda?: MonedaTransaccion;
  include_deleted?: boolean;
  sort_by?: string;
  order?: 'asc' | 'desc';
}

export interface PaginatedResponse<T> {
  transacciones?: T[];
  items?: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next?: boolean;
  has_prev?: boolean;
}

export interface TransaccionOperationResult {
  success: boolean;
  message: string;
  transaccion_id?: number;
  errors?: Array<{
    field: string;
    message: string;
    code: string;
  }>;
}

// Specialized interfaces
export interface SaldoCajaResponse {
  caja_id: number;
  saldo: number;
  moneda: MonedaTransaccion;
  fecha_calculo: string;
}

export interface StockProductoResponse {
  producto_id: number;
  bodega_id?: number;
  stock_disponible: number;
  fecha_calculo: string;
}

export interface ValidacionTransferencia {
  es_valida: boolean;
  mensaje: string;
  detalles: Record<string, any>;
}

export interface FlujoCajaResponse {
  caja_id: number;
  fecha_desde: string;
  fecha_hasta: string;
  saldo_inicial: number;
  total_ingresos: number;
  total_egresos: number;
  saldo_final: number;
  movimientos_detalle: Array<Record<string, any>>;
  moneda: MonedaTransaccion;
}

// Export formats
export interface ExportParams extends TransaccionFilters {
  format?: 'csv' | 'json';
}

// Related entities for selects
export interface Sucursal {
  id: number;
  name: string;
  address: string;
  is_active: boolean;
}

export interface Caja {
  id: number;
  codigo: string;
  nombre: string;
  sucursal_id: number;
  estado: string;
  moneda: MonedaTransaccion;
}

export interface Cliente {
  id: number;
  codigo: string;
  nombre_completo: string;
  email?: string;
  telefono: string;
}

export interface Proveedor {
  id: number;
  codigo: string;
  nombre_comercial: string;
  razon_social: string;
  email?: string;
  telefono: string;
}

export interface Producto {
  id: number;
  codigo: string;
  nombre: string;
  precio_venta: number;
  stock_minimo: number;
}

// Type guards and validation
export function validateTransaccionCreate(data: TransaccionCreate): {
  isValid: boolean;
  errors: Record<string, string>;
} {
  const errors: Record<string, string> = {};

  // Required fields
  if (!data.tipo) errors.tipo = 'Tipo de transacción es requerido';
  if (!data.sucursal_id) errors.sucursal_id = 'Sucursal es requerida';
  if (!data.monto_total || data.monto_total <= 0) {
    errors.monto_total = 'Monto total debe ser mayor a 0';
  }

  // Business rules validation
  if (data.tipo === 'transferencia') {
    if (!data.caja_origen_id) errors.caja_origen_id = 'Caja origen requerida para transferencias';
    if (!data.caja_destino_id) errors.caja_destino_id = 'Caja destino requerida para transferencias';
    if (data.caja_origen_id === data.caja_destino_id) {
      errors.caja_destino_id = 'Caja destino debe ser diferente a caja origen';
    }
  }

  // Note: Temporarily relaxed validation for development
  // if (['venta', 'devolucion'].includes(data.tipo) && data.subtipo !== 'devolucion_proveedor') {
  //   if (!data.cliente_id) errors.cliente_id = 'Cliente requerido para ventas y devoluciones';
  // }

  // if (['compra'].includes(data.tipo) || data.subtipo === 'devolucion_proveedor') {
  //   if (!data.proveedor_id) errors.proveedor_id = 'Proveedor requerido para compras';
  // }

  if (data.moneda !== 'GTQ' && !data.tipo_cambio) {
    errors.tipo_cambio = 'Tipo de cambio requerido para moneda diferente a GTQ';
  }

  // Validate detail consistency
  if (data.detalles && data.detalles.length > 0) {
    const totalDetalles = data.detalles.reduce((sum, detalle) => sum + detalle.total_linea, 0);
    const diferencia = Math.abs(data.monto_total - totalDetalles);
    if (diferencia > 0.01) {
      errors.detalles = 'La suma de detalles no coincide con el monto total';
    }
  }

  return {
    isValid: Object.keys(errors).length === 0,
    errors
  };
}

// Utility functions
export function generateIdempotencyKey(): string {
  return uuidv4();
}

export function formatTransaccionNumber(numero: string): string {
  return numero || 'Pendiente';
}

export function getEstadoBadgeColor(estado: EstadoTransaccion): string {
  switch (estado) {
    case 'registrado': return 'bg-slate-100 text-slate-800';
    case 'confirmado': return 'bg-green-100 text-green-800';
    case 'anulado': return 'bg-red-100 text-red-800';
    default: return 'bg-gray-100 text-gray-800';
  }
}

export function getTipoBadgeColor(tipo: TipoTransaccion): string {
  switch (tipo) {
    case 'ingreso': return 'bg-blue-100 text-blue-800';
    case 'egreso': return 'bg-orange-100 text-orange-800';
    case 'transferencia': return 'bg-purple-100 text-purple-800';
    case 'venta': return 'bg-green-100 text-green-800';
    case 'compra': return 'bg-amber-100 text-amber-800';
    case 'ajuste_inventario': return 'bg-indigo-100 text-indigo-800';
    case 'devolucion': return 'bg-red-100 text-red-800';
    default: return 'bg-gray-100 text-gray-800';
  }
}

export function canEdit(transaccion: Transaccion): boolean {
  // Solo se pueden editar transacciones en estado registrado
  if (transaccion.estado !== 'registrado') {
    return false;
  }

  // No se pueden editar transacciones conciliadas
  if (transaccion.is_reconciled) {
    return false;
  }

  // No se pueden editar transacciones eliminadas (soft delete)
  if (transaccion.deleted_at) {
    return false;
  }

  return true;
}

export function canConfirm(transaccion: Transaccion): boolean {
  // Solo se pueden confirmar transacciones registradas
  if (transaccion.estado !== 'registrado') {
    return false;
  }

  // No se pueden confirmar transacciones eliminadas
  if (transaccion.deleted_at) {
    return false;
  }

  return true;
}

export function canCancel(transaccion: Transaccion): boolean {
  // Se pueden anular transacciones registradas o confirmadas
  if (!['registrado', 'confirmado'].includes(transaccion.estado)) {
    return false;
  }

  // No se pueden anular transacciones eliminadas
  if (transaccion.deleted_at) {
    return false;
  }

  // No se pueden anular transacciones conciliadas
  if (transaccion.is_reconciled) {
    return false;
  }

  return true;
}

export function canDelete(transaccion: Transaccion): boolean {
  // Solo se pueden eliminar transacciones registradas
  if (transaccion.estado !== 'registrado') {
    return false;
  }

  // Ya eliminadas no se pueden eliminar de nuevo
  if (transaccion.deleted_at) {
    return false;
  }

  // No se pueden eliminar transacciones conciliadas
  if (transaccion.is_reconciled) {
    return false;
  }

  return true;
}

export function getTransactionAge(transaccion: Transaccion): number {
  const transactionDate = new Date(transaccion.fecha);
  const now = new Date();
  const diffTime = Math.abs(now.getTime() - transactionDate.getTime());
  return Math.ceil(diffTime / (1000 * 60 * 60 * 24)); // days
}

export function isTransactionTooOld(transaccion: Transaccion, maxDays: number = 7): boolean {
  return getTransactionAge(transaccion) > maxDays;
}

export function getEditLimitations(transaccion: Transaccion): string[] {
  const limitations: string[] = [];

  if (transaccion.estado !== 'registrado') {
    limitations.push(`Estado actual: ${transaccion.estado} (solo se pueden editar transacciones registradas)`);
  }

  if (transaccion.is_reconciled) {
    limitations.push('La transacción está conciliada');
  }

  if (transaccion.deleted_at) {
    limitations.push('La transacción está eliminada');
  }

  if (isTransactionTooOld(transaccion)) {
    limitations.push(`La transacción tiene ${getTransactionAge(transaccion)} días (máximo 7 días para edición)`);
  }

  return limitations;
}


export function canRestore(transaccion: Transaccion): boolean {
  return !!transaccion.deleted_at;
}

class TransaccionesAPI {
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

    // Add auth header if available
    const accessToken = Cookies.get('access_token');
    if (accessToken) {
      (config.headers as Record<string, string>)['Authorization'] = `Bearer ${accessToken}`;
    }

    try {
      const response = await fetch(url, config);

      // Always read response body as text first
      const responseText = await response.text();

      // Try to parse JSON, fallback to text
      let responseData;
      try {
        responseData = responseText ? JSON.parse(responseText) : {};
      } catch {
        responseData = { detail: responseText };
      }

      if (!response.ok) {
        // Handle 422 Validation Errors (Pydantic format)
        if (response.status === 422) {
          const fieldErrors: Record<string, string[]> = {};
          let message = 'Errores de validación';

          if (Array.isArray(responseData.detail)) {
            responseData.detail.forEach((err: any) => {
              const field = err.loc?.[err.loc.length - 1] || 'unknown';
              if (!fieldErrors[field]) fieldErrors[field] = [];
              fieldErrors[field].push(err.msg || 'Error de validación');
            });

            const fieldNames = Object.keys(fieldErrors);
            if (fieldNames.length > 0) {
              message = `Errores en: ${fieldNames.join(', ')}`;
            }
          }

          throw new ApiError(422, message, fieldErrors, responseData);
        }

        // Handle other errors
        const message = responseData.detail || responseData.message || `HTTP ${response.status}`;
        throw new ApiError(response.status, message, undefined, responseData);
      }

      return responseText ? responseData : ({} as T);

    } catch (error) {
      if (error instanceof ApiError) {
        throw error;
      }

      if (error instanceof Error) {
        throw new ApiError(0, error.message, undefined, error);
      }

      throw new ApiError(0, 'Error de conexión', undefined, error);
    }
  }

  // Main CRUD operations
  async getAll(params?: TransaccionFilters & { page?: number; limit?: number }): Promise<PaginatedResponse<TransaccionListItem>> {
    const searchParams = new URLSearchParams();

    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('page_size', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.tipo) searchParams.set('tipo', params.tipo);
    if (params?.estado) searchParams.set('estado', params.estado);
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.caja_id) searchParams.set('caja_id', params.caja_id.toString());
    if (params?.cliente_id) searchParams.set('cliente_id', params.cliente_id.toString());
    if (params?.proveedor_id) searchParams.set('proveedor_id', params.proveedor_id.toString());
    if (params?.fecha_desde) searchParams.set('fecha_desde', params.fecha_desde);
    if (params?.fecha_hasta) searchParams.set('fecha_hasta', params.fecha_hasta);
    if (params?.moneda) searchParams.set('moneda', params.moneda);
    if (params?.include_deleted !== undefined) searchParams.set('include_deleted', params.include_deleted.toString());
    if (params?.sort_by) searchParams.set('order_by', params.sort_by);
    if (params?.order) searchParams.set('order_direction', params.order);

    const query = searchParams.toString();
    const response = await this.request<PaginatedResponse<TransaccionListItem>>(`/transacciones${query ? `?${query}` : ''}`);

    // Handle both response formats (backend might return 'transacciones' or 'items')
    if (response.transacciones) {
      return {
        ...response,
        items: response.transacciones
      };
    }

    return response;
  }

  async getById(id: number): Promise<Transaccion> {
    return await this.request<Transaccion>(`/transacciones/${id}`);
  }

  async getByNumero(numero: string): Promise<Transaccion> {
    return await this.request<Transaccion>(`/transacciones/numero/${numero}`);
  }

  async create(transaccionData: TransaccionCreate, options?: { idempotencyKey?: string }): Promise<Transaccion> {
    const headers: Record<string, string> = {};

    // Add idempotency key
    if (options?.idempotencyKey) {
      headers['Idempotency-Key'] = options.idempotencyKey;
    }

    return await this.request<Transaccion>('/transacciones', {
      method: 'POST',
      headers,
      body: JSON.stringify(transaccionData),
    });
  }

  async update(id: number, transaccionData: TransaccionUpdate): Promise<Transaccion> {
    return await this.request<Transaccion>(`/transacciones/${id}`, {
      method: 'PUT',
      body: JSON.stringify(transaccionData),
    });
  }

  async delete(id: number): Promise<TransaccionOperationResult> {
    const response = await this.request<any>(`/transacciones/${id}`, {
      method: 'DELETE',
    });

    return {
      success: true,
      message: response.message || 'Transacción eliminada correctamente',
      transaccion_id: id
    };
  }

  async restore(id: number): Promise<TransaccionOperationResult> {
    const response = await this.request<any>(`/transacciones/${id}/restore`, {
      method: 'POST',
    });

    return {
      success: true,
      message: response.message || 'Transacción restaurada correctamente',
      transaccion_id: id
    };
  }

  // State management operations
  async confirm(id: number, options?: { idempotencyKey?: string }): Promise<Transaccion> {
    const headers: Record<string, string> = {};

    if (options?.idempotencyKey) {
      headers['Idempotency-Key'] = options.idempotencyKey;
    }

    return await this.request<Transaccion>(`/transacciones/${id}/confirmar`, {
      method: 'POST',
      headers,
    });
  }

  async cancel(id: number, motivo: string): Promise<Transaccion> {
    return await this.request<Transaccion>(`/transacciones/${id}/anular`, {
      method: 'POST',
      body: JSON.stringify({ motivo }),
    });
  }

  // Specialized creation methods
  async createTransferencia(data: {
    sucursal_id: number;
    caja_origen_id: number;
    caja_destino_id: number;
    monto: number;
    descripcion: string;
    metadata?: Record<string, any>;
  }): Promise<Transaccion> {
    const params = new URLSearchParams();
    params.set('sucursal_id', data.sucursal_id.toString());
    params.set('caja_origen_id', data.caja_origen_id.toString());
    params.set('caja_destino_id', data.caja_destino_id.toString());
    params.set('monto', data.monto.toString());
    params.set('descripcion', data.descripcion);

    if (data.metadata) {
      params.set('metadata', JSON.stringify(data.metadata));
    }

    return await this.request<Transaccion>(`/transacciones/transferencias?${params.toString()}`, {
      method: 'POST',
    });
  }

  async createAjusteInventario(data: {
    sucursal_id: number;
    producto_id: number;
    bodega_id: number;
    cantidad_ajuste: number;
    costo_unitario: number;
    motivo: string;
    observaciones?: string;
  }): Promise<Transaccion> {
    const params = new URLSearchParams();
    Object.entries(data).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        params.set(key, value.toString());
      }
    });

    return await this.request<Transaccion>(`/transacciones/ajustes-inventario?${params.toString()}`, {
      method: 'POST',
    });
  }

  // Query and validation methods
  async getSaldoCaja(cajaId: number): Promise<SaldoCajaResponse> {
    try {
      return await this.request<SaldoCajaResponse>(`/transacciones/cajas/${cajaId}/saldo`);
    } catch (error) {
      console.warn('Backend not available, using mock saldo data');
      // Mock data for development
      return {
        caja_id: cajaId,
        saldo: 1000.00,
        moneda: 'GTQ' as MonedaTransaccion,
        fecha_calculo: new Date().toISOString()
      };
    }
  }

  async getStockProducto(productoId: number, bodegaId?: number): Promise<StockProductoResponse> {
    const params = bodegaId ? `?bodega_id=${bodegaId}` : '';
    return await this.request<StockProductoResponse>(`/transacciones/productos/${productoId}/stock${params}`);
  }

  async validateTransferencia(cajaOrigenId: number, cajaDestinoId: number, monto: number): Promise<ValidacionTransferencia> {
    const params = new URLSearchParams({
      caja_origen_id: cajaOrigenId.toString(),
      caja_destino_id: cajaDestinoId.toString(),
      monto: monto.toString()
    });

    return await this.request<ValidacionTransferencia>(`/transacciones/transferencias/validar?${params.toString()}`, {
      method: 'POST',
    });
  }

  async getFlujoCaja(cajaId: number, fechaDesde: string, fechaHasta: string): Promise<FlujoCajaResponse> {
    const params = new URLSearchParams({
      fecha_desde: fechaDesde,
      fecha_hasta: fechaHasta
    });

    return await this.request<FlujoCajaResponse>(`/transacciones/cajas/${cajaId}/flujo?${params.toString()}`);
  }

  // Advanced search
  async search(filtros: TransaccionFilters, limit?: number): Promise<TransaccionListItem[]> {
    const response = await this.request<TransaccionListItem[]>('/transacciones/search', {
      method: 'POST',
      body: JSON.stringify(filtros),
    });

    return response;
  }

  // Export functions (generate client-side if backend doesn't support)
  async exportData(params: ExportParams): Promise<Blob> {
    // Try backend export first
    try {
      const searchParams = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          searchParams.set(key, value.toString());
        }
      });

      const response = await fetch(`${API_BASE_URL}/transacciones/export?${searchParams.toString()}`, {
        headers: {
          'Authorization': `Bearer ${Cookies.get('access_token')}`,
        },
      });

      if (response.ok) {
        return await response.blob();
      }
    } catch (error) {
      console.warn('Backend export not available, generating client-side');
    }

    // Fallback to client-side export
    const data = await this.getAll(params);
    const items = data.transacciones || data.items || [];

    if (params.format === 'json') {
      return new Blob([JSON.stringify(items, null, 2)], { type: 'application/json' });
    }

    // CSV export
    const csv = this.generateCSV(items);
    return new Blob([csv], { type: 'text/csv' });
  }

  private generateCSV(items: TransaccionListItem[]): string {
    const headers = [
      'Número',
      'Tipo',
      'Estado',
      'Sucursal ID',
      'Caja Origen',
      'Caja Destino',
      'Cliente ID',
      'Proveedor ID',
      'Moneda',
      'Monto Total',
      'Fecha',
      'Creado'
    ];

    const rows = items.map(item => [
      item.numero_transaccion,
      item.tipo,
      item.estado,
      item.sucursal_id,
      item.caja_origen_id || '',
      item.caja_destino_id || '',
      item.cliente_id || '',
      item.proveedor_id || '',
      item.moneda,
      item.monto_total,
      item.fecha,
      item.created_at
    ]);

    return [headers, ...rows]
      .map(row => row.map(cell => `"${cell}"`).join(','))
      .join('\n');
  }

  // Related entities API calls
  async getSucursales(): Promise<Sucursal[]> {
    try {
      return await this.request<Sucursal[]>('/branches/?is_active=true');
    } catch (error) {
      console.warn('Backend not available, using mock data for sucursales');
      // Mock data for development
      return [
        {
          id: 1,
          name: 'Sucursal Principal',
          address: 'Guatemala City',
          is_active: true
        }
      ];
    }
  }

  async getCajas(sucursalId?: number): Promise<Caja[]> {
    try {
      const params = new URLSearchParams();
      params.set('limit', '100'); // Get all cajas
      if (sucursalId) {
        params.set('sucursal_id', sucursalId.toString());
      }

      const response = await this.request<{ items: Caja[] }>(`/cajas?${params.toString()}`);
      return response.items || [];
    } catch (error) {
      console.warn('Backend not available, using mock data for cajas');
      // Mock data for development
      return [
        {
          id: 1,
          codigo: 'CAJA001',
          nombre: 'Caja Principal Admin',
          sucursal_id: 1,
          estado: 'ABIERTA',
          moneda: 'GTQ'
        }
      ];
    }
  }

  async getClientes(search?: string): Promise<Cliente[]> {
    const params = search ? `?search=${encodeURIComponent(search)}` : '?limit=50';
    return await this.request<{ items: Cliente[] }>(`/clientes${params}`).then(r => r.items);
  }

  async getProveedores(search?: string): Promise<Proveedor[]> {
    const params = search ? `?search=${encodeURIComponent(search)}` : '?limit=50';
    return await this.request<{ items: Proveedor[] }>(`/proveedores${params}`).then(r => r.items);
  }

  async getProductos(search?: string): Promise<Producto[]> {
    const params = search ? `?search=${encodeURIComponent(search)}` : '?limit=50';
    return await this.request<{ items: Producto[] }>(`/productos${params}`).then(r => r.items);
  }
}

export const transaccionesAPI = new TransaccionesAPI();
