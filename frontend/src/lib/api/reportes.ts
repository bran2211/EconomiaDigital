import { API_BASE_URL } from '../../config/env';
/**
 * API client para reportes
 */

export interface ReporteClientesFiltros {
  fecha_desde?: string | null;
  fecha_hasta?: string | null;
  estado?: boolean | null;
  busqueda?: string | null;
  agrupar_por?: string;
}

export interface ClienteReporteItem {
  codigo: string;
  nombre_completo: string;
  email: string | null;
  telefono: string;
  direccion: string | null;
  fecha_registro: string;
  estado: string;
  sucursal: string | null;
}

export interface ReporteClientesEstadisticas {
  total_clientes: number;
  clientes_activos: number;
  clientes_inactivos: number;
  clientes_con_email: number;
  fecha_generacion: string;
}

export interface ReporteClientesGrupo {
  nombre_grupo: string;
  total_clientes: number;
  clientes: ClienteReporteItem[];
}

export interface ReporteClientesResponse {
  filtros_aplicados: ReporteClientesFiltros;
  estadisticas: ReporteClientesEstadisticas;
  grupos: ReporteClientesGrupo[];
}

/**
 * Genera el reporte de clientes con los filtros especificados
 */
export async function generarReporteClientes(
  filtros: ReporteClientesFiltros,
  token: string
): Promise<ReporteClientesResponse> {
  const response = await fetch(`${API_BASE_URL}/reportes/clientes`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar reporte');
  }

  return response.json();
}

/**
 * Descarga el PDF del reporte de clientes
 */
export async function descargarPDFReporteClientes(
  filtros: ReporteClientesFiltros,
  token: string
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/reportes/clientes/pdf`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar PDF');
  }

  return response.blob();
}

// ============================================
// Reporte de Ventas
// ============================================

export interface ReporteVentasFiltros {
  fecha_desde: string;
  fecha_hasta: string;
  estado?: string | null;
  tipo_venta?: string | null;
  origen_venta?: string | null;
  sucursal_id?: number | null;
  vendedor_id?: number | null;
  incluir_detalles?: boolean;
  agrupar_por?: string;
}

export interface DetalleVentaReporteItem {
  producto_nombre: string;
  cantidad: number;
  precio_unitario: number;
  descuento: number;
  subtotal: number;
}

export interface VentaReporteItem {
  numero_venta: string;
  fecha_venta: string;
  cliente_nombre: string;
  vendedor_nombre: string;
  sucursal_nombre: string;
  tipo_venta: string;
  estado: string;
  subtotal: number;
  total_descuento: number;
  total_impuesto: number;
  total: number;
  detalles?: DetalleVentaReporteItem[] | null;
}

export interface ReporteVentasEstadisticas {
  total_ventas: number;
  monto_total: number;
  monto_descuentos: number;
  monto_impuestos: number;
  promedio_venta: number;
  ventas_por_estado: Record<string, number>;
  ventas_por_tipo: Record<string, number>;
  fecha_generacion: string;
}

export interface ReporteVentasGrupo {
  nombre_grupo: string;
  total_ventas: number;
  monto_total: number;
  ventas: VentaReporteItem[];
}

export interface ReporteVentasResponse {
  filtros_aplicados: ReporteVentasFiltros;
  estadisticas: ReporteVentasEstadisticas;
  grupos: ReporteVentasGrupo[];
}

/**
 * Genera el reporte de ventas con los filtros especificados
 */
export async function generarReporteVentas(
  filtros: ReporteVentasFiltros,
  token: string
): Promise<ReporteVentasResponse> {
  const response = await fetch(`${API_BASE_URL}/reportes/ventas`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar reporte');
  }

  return response.json();
}

/**
 * Descarga el PDF del reporte de ventas
 */
export async function descargarPDFReporteVentas(
  filtros: ReporteVentasFiltros,
  token: string
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/reportes/ventas/pdf`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar PDF');
  }

  return response.blob();
}

// ============================================
// Reporte de Productos Más Vendidos
// ============================================

export interface ProductosMasVendidosFiltros {
  fecha_desde: string;
  fecha_hasta: string;
  sucursal_id?: number | null;
  origen_venta?: string | null;
  limit?: number;
}

export interface ProductoMasVendido {
  producto_id: number;
  descripcion_producto: string;
  cantidad_vendida: number;
  monto_total: number;
  numero_ventas: number;
}

/**
 * Obtiene los productos más vendidos según los filtros
 */
export async function obtenerProductosMasVendidos(
  filtros: ProductosMasVendidosFiltros,
  token: string
): Promise<ProductoMasVendido[]> {
  const response = await fetch(`${API_BASE_URL}/reportes/productos-mas-vendidos`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al obtener productos más vendidos');
  }

  return response.json();
}

// ============================================
// Reporte de Cajas
// ============================================

export interface ReporteCajasFiltros {
  fecha_desde: string;
  fecha_hasta: string;
  sucursal_id?: number | null;
  caja_id?: number | null;
  tipo_movimiento?: string | null;
  origen?: string | null;
  incluir_movimientos?: boolean;
}

export interface MovimientoCajaReporteItem {
  fecha_hora: string;
  tipo: string;
  origen: string;
  concepto: string;
  referencia: string | null;
  monto: number;
  usuario_nombre: string | null;
  recibo_num: number | null;
}

export interface ResumenOrigenItem {
  origen: string;
  total_ingresos: number;
  total_egresos: number;
  cantidad_movimientos: number;
}

export interface CajaReporteInfo {
  id: number;
  codigo: string;
  nombre: string;
  sucursal_nombre: string;
  estado: string;
  saldo_inicial: number;
  saldo_actual: number;
  moneda: string;
}

export interface ReporteCajasEstadisticas {
  total_ingresos: number;
  total_egresos: number;
  cantidad_ingresos: number;
  cantidad_egresos: number;
  saldo_inicial_periodo: number;
  saldo_final_periodo: number;
  diferencia: number;
  resumen_por_origen: ResumenOrigenItem[];
  fecha_generacion: string;
}

export interface ReporteCajasResponse {
  filtros_aplicados: ReporteCajasFiltros;
  caja_info: CajaReporteInfo | null;
  estadisticas: ReporteCajasEstadisticas;
  movimientos: MovimientoCajaReporteItem[] | null;
}

/**
 * Genera el reporte de cajas con los filtros especificados
 */
export async function generarReporteCajas(
  filtros: ReporteCajasFiltros,
  token: string
): Promise<ReporteCajasResponse> {
  const response = await fetch(`${API_BASE_URL}/reportes/cajas`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar reporte de cajas');
  }

  return response.json();
}

/**
 * Descarga el PDF del reporte de cajas
 */
export async function descargarPDFReporteCajas(
  filtros: ReporteCajasFiltros,
  token: string
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/reportes/cajas/pdf`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar PDF de cajas');
  }

  return response.blob();
}

// ============================================
// Reporte de Inventarios
// ============================================

export interface ReporteInventarioFiltros {
  sucursal_id?: number | null;
  tipo_id?: number | null;
  clase_id?: number | null;
  stock_minimo?: number | null;
  stock_maximo?: number | null;
  solo_stock_bajo?: boolean;
  solo_sin_stock?: boolean;
  estado?: boolean | null;
  busqueda?: string | null;
  agrupar_por?: string;
  incluir_valorizado?: boolean;
}

export interface ProductoInventarioItem {
  producto_id: number;
  codigo: string;
  nombre: string;
  marca: string | null;
  modelo: string | null;
  tipo_nombre: string;
  clase_nombre: string;
  cantidad: number;
  stock_minimo: number | null;
  stock_maximo: number | null;
  estado_stock: string;
  precio_unitario: number;
  valor_total: number | null;
  sucursal_id: number;
  sucursal_nombre: string;
  is_status: boolean;
}

export interface ReporteInventarioEstadisticas {
  total_productos: number;
  total_unidades: number;
  valor_total_inventario: number;
  productos_sin_stock: number;
  productos_stock_bajo: number;
  productos_stock_normal: number;
  productos_stock_exceso: number;
  productos_activos: number;
  productos_inactivos: number;
  fecha_generacion: string;
}

export interface ReporteInventarioGrupo {
  nombre_grupo: string;
  total_productos: number;
  total_unidades: number;
  valor_total: number | null;
  productos: ProductoInventarioItem[];
}

export interface ReporteInventarioResponse {
  filtros_aplicados: ReporteInventarioFiltros;
  estadisticas: ReporteInventarioEstadisticas;
  grupos: ReporteInventarioGrupo[];
}

/**
 * Genera el reporte de inventario con los filtros especificados
 */
export async function generarReporteInventario(
  filtros: ReporteInventarioFiltros,
  token: string
): Promise<ReporteInventarioResponse> {
  const response = await fetch(`${API_BASE_URL}/reportes/inventario`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar reporte de inventario');
  }

  return response.json();
}

/**
 * Descarga el PDF del reporte de inventario
 */
export async function descargarPDFReporteInventario(
  filtros: ReporteInventarioFiltros,
  token: string
): Promise<Blob> {
  const response = await fetch(`${API_BASE_URL}/reportes/inventario/pdf`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(filtros),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Error al generar PDF de inventario');
  }

  return response.blob();
}
