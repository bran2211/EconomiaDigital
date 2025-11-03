import Cookies from 'js-cookie';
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

export interface Cliente {
  id: number;
  codigo: string;
  nombres: string;
  apellidos: string;
  nombre_completo: string;
  email?: string;
  telefono: string;
  nit?: string;
  dpi?: string;
  fecha_nacimiento?: string;
  genero?: 'masculino' | 'femenino' | 'otro' | 'no_especifica';
  tiene_credito: boolean;
  limite_credito: number;
  plazo_max_meses: number;
  score_riesgo: number;
  lista_negra: boolean;
  sucursal_id?: number;
  is_status: boolean;
  created_at: string;
  updated_at?: string;
  deleted_at?: string;
  created_by?: number;
  updated_by?: number;
  deleted_by?: number;
  // Propiedades calculadas
  es_mayor_de_edad: boolean;
  puede_solicitar_credito: boolean;
  esta_bloqueado_para_credito: boolean;
}

export interface ClienteCreate {
  nombres: string;
  apellidos: string;
  email?: string;
  telefono: string;
  nit?: string;
  dpi?: string;
  fecha_nacimiento?: string;
  genero?: 'masculino' | 'femenino' | 'otro' | 'no_especifica';
  sucursal_id?: number;
  // Campos de crédito requeridos
  tiene_credito?: boolean;
  limite_credito?: number;
  plazo_max_meses?: number;
  score_riesgo?: number;
  lista_negra?: boolean;
  is_status?: boolean;
}

export interface ClienteUpdate {
  nombres?: string;
  apellidos?: string;
  email?: string;
  telefono?: string;
  nit?: string;
  dpi?: string;
  fecha_nacimiento?: string;
  genero?: 'masculino' | 'femenino' | 'otro' | 'no_especifica';
  sucursal_id?: number;
  is_status?: boolean;
}

export interface ClienteCreditoUpdate {
  limite_credito: number;
  plazo_max_meses: number;
}

export interface ClienteFilters {
  search?: string;
  is_status?: boolean;
  tiene_credito?: boolean;
  lista_negra?: boolean;
  sucursal_id?: number;
  score_min?: number;
  score_max?: number;
  plazo_max_meses?: number;
  created_from?: string;
  created_to?: string;
  sort_by?: string;
  order?: 'asc' | 'desc';
  include_deleted?: boolean;
}

export interface ClienteListItem {
  id: number;
  codigo: string;
  nombre_completo: string;
  email?: string;
  telefono: string;
  tiene_credito: boolean;
  limite_credito: number;
  score_riesgo: number;
  lista_negra: boolean;
  is_status: boolean;
  sucursal_id?: number;
  created_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ClienteOperationResult {
  success: boolean;
  message: string;
  cliente_id?: number;
  errors?: Array<{
    field: string;
    message: string;
    code: string;
  }>;
}

export interface ClienteEstadisticas {
  total_clientes: number;
  clientes_activos: number;
  clientes_con_credito: number;
  clientes_lista_negra: number;
  limite_credito_total: number;
  promedio_score_riesgo: number;
  promedio_limite_credito: number;
}

export interface Sucursal {
  id: number;
  name: string;
  address: string;
  is_active: boolean;
}

// Normalization functions
function normalizePhoneGT(phone: string): string {
  if (!phone) return phone;
  
  // Remove spaces, dashes, parentheses
  const cleaned = phone.replace(/[\s\-\(\)]/g, '');
  
  // If it's 8 digits, add +502 prefix
  if (/^\d{8}$/.test(cleaned)) {
    return `+502${cleaned}`;
  }
  
  // If it already has +502 or 502, ensure proper format
  if (/^(\+?502)?\d{8}$/.test(cleaned)) {
    const digits = cleaned.replace(/^\+?502/, '');
    return `+502${digits}`;
  }
  
  return phone; // Return as-is if doesn't match expected patterns
}

function normalizeNIT(nit: string): string {
  if (!nit) return nit;
  
  const cleaned = nit.trim().toUpperCase();
  
  // Handle CF variations
  if (['CF', 'C/F', 'C.F'].includes(cleaned)) {
    return 'CF';
  }
  
  return cleaned;
}

function normalizeClientePayload(formData: any): ClienteCreate {
  // Required fields
  if (!formData.nombres?.trim() || !formData.apellidos?.trim()) {
    throw new Error('Nombres y apellidos son requeridos');
  }

  const payload: ClienteCreate = {
    nombres: formData.nombres.trim(),
    apellidos: formData.apellidos.trim(),
  };

  // telefono is required, must be normalized
  if (formData.telefono?.trim()) {
    payload.telefono = normalizePhoneGT(formData.telefono.trim());
  } else {
    throw new Error('Teléfono es requerido');
  }

  // Optional fields - only include if they have values
  if (formData.email?.trim()) {
    payload.email = formData.email.trim().toLowerCase();
  }

  if (formData.nit?.trim()) {
    payload.nit = normalizeNIT(formData.nit.trim());
  }

  if (formData.dpi?.trim()) {
    payload.dpi = formData.dpi.trim();
  }

  if (formData.fecha_nacimiento) {
    payload.fecha_nacimiento = formData.fecha_nacimiento;
  }

  if (formData.genero) {
    payload.genero = formData.genero;
  }

  if (formData.sucursal_id) {
    payload.sucursal_id = formData.sucursal_id;
  }

  return payload;
}

class ClientesAPI {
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
            // Standard FastAPI/Pydantic format: {"detail": [{"loc": ["field"], "msg": "error"}]}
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

        // Handle 409 Conflict Errors (Duplicates)
        if (response.status === 409) {
          const message = responseData.detail || 'Ya existe un registro con estos datos';
          throw new ApiError(409, message, undefined, responseData);
        }

        // Handle 400 Bad Request
        if (response.status === 400) {
          const message = responseData.detail || 'Solicitud inválida';
          throw new ApiError(400, message, undefined, responseData);
        }

        // Handle 500+ Server Errors
        if (response.status >= 500) {
          throw new ApiError(response.status, 'Error de servidor', undefined, responseData);
        }

        // Handle other errors
        const message = responseData.detail || responseData.message || `HTTP ${response.status}`;
        throw new ApiError(response.status, message, undefined, responseData);
      }

      // Success - return parsed data or empty object for no-content responses
      return responseText ? responseData : ({} as T);
      
    } catch (error) {
      // Re-throw ApiError instances
      if (error instanceof ApiError) {
        throw error;
      }
      
      // Wrap other errors in ApiError
      if (error instanceof Error) {
        throw new ApiError(0, error.message, undefined, error);
      }
      
      throw new ApiError(0, 'Error de conexión', undefined, error);
    }
  }

  // Get paginated clientes
  async getAll(params?: ClienteFilters & { page?: number; limit?: number }): Promise<PaginatedResponse<ClienteListItem>> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());
    if (params?.search) searchParams.set('search', params.search);
    if (params?.is_status !== undefined) searchParams.set('is_status', params.is_status.toString());
    if (params?.tiene_credito !== undefined) searchParams.set('tiene_credito', params.tiene_credito.toString());
    if (params?.lista_negra !== undefined) searchParams.set('lista_negra', params.lista_negra.toString());
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.score_min !== undefined) searchParams.set('score_min', params.score_min.toString());
    if (params?.score_max !== undefined) searchParams.set('score_max', params.score_max.toString());
    if (params?.plazo_max_meses) searchParams.set('plazo_max_meses', params.plazo_max_meses.toString());
    if (params?.created_from) searchParams.set('created_from', params.created_from);
    if (params?.created_to) searchParams.set('created_to', params.created_to);
    if (params?.sort_by) searchParams.set('sort_by', params.sort_by);
    if (params?.order) searchParams.set('order', params.order);
    if (params?.include_deleted) searchParams.set('include_deleted', params.include_deleted.toString());

    const query = searchParams.toString();
    return await this.request<PaginatedResponse<ClienteListItem>>(`/clientes/${query ? `?${query}` : ''}`);
  }

  // Get cliente by ID
  async getById(id: number): Promise<Cliente> {
    return await this.request<Cliente>(`/clientes/${id}`);
  }

  // Get cliente by codigo
  async getByCodigo(codigo: string): Promise<Cliente> {
    return await this.request<Cliente>(`/clientes/codigo/${codigo}`);
  }

  // Create cliente
  async create(clienteData: ClienteCreate): Promise<Cliente> {
    const normalizedData = normalizeClientePayload(clienteData);
    return await this.request<Cliente>('/clientes', {
      method: 'POST',
      body: JSON.stringify(normalizedData),
    });
  }

  // Update cliente
  async update(id: number, clienteData: ClienteUpdate): Promise<Cliente> {
    return await this.request<Cliente>(`/clientes/${id}`, {
      method: 'PUT',
      body: JSON.stringify(clienteData),
    });
  }

  // Soft delete cliente
  async delete(id: number, deletedBy?: number): Promise<ClienteOperationResult> {
    const params = deletedBy ? `?deleted_by=${deletedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}${params}`, {
      method: 'DELETE',
    });
  }

  // Restore cliente
  async restore(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/restore${params}`, {
      method: 'PATCH',
    });
  }

  // Activate cliente
  async activate(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/activate${params}`, {
      method: 'PATCH',
    });
  }

  // Deactivate cliente
  async deactivate(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/deactivate${params}`, {
      method: 'PATCH',
    });
  }

  // Update cliente credit
  async updateCredito(id: number, creditoData: ClienteCreditoUpdate, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/credito${params}`, {
      method: 'PATCH',
      body: JSON.stringify(creditoData),
    });
  }

  // Deactivate cliente credit
  async deactivateCredito(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/credito${params}`, {
      method: 'DELETE',
    });
  }

  // Add to blacklist
  async addToBlacklist(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/lista-negra${params}`, {
      method: 'PATCH',
    });
  }

  // Remove from blacklist
  async removeFromBlacklist(id: number, updatedBy?: number): Promise<ClienteOperationResult> {
    const params = updatedBy ? `?updated_by=${updatedBy}` : '';
    return await this.request<ClienteOperationResult>(`/clientes/${id}/lista-negra${params}`, {
      method: 'DELETE',
    });
  }

  // Special queries
  async getConCredito(params?: { sucursal_id?: number; page?: number; limit?: number }): Promise<PaginatedResponse<ClienteListItem>> {
    const searchParams = new URLSearchParams();
    
    if (params?.sucursal_id) searchParams.set('sucursal_id', params.sucursal_id.toString());
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());

    const query = searchParams.toString();
    return await this.request<PaginatedResponse<ClienteListItem>>(`/clientes/con-credito${query ? `?${query}` : ''}`);
  }

  async getListaNegra(params?: { page?: number; limit?: number }): Promise<PaginatedResponse<ClienteListItem>> {
    const searchParams = new URLSearchParams();
    
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());

    const query = searchParams.toString();
    return await this.request<PaginatedResponse<ClienteListItem>>(`/clientes/lista-negra${query ? `?${query}` : ''}`);
  }

  async getSinActividad(params?: { dias?: number; page?: number; limit?: number }): Promise<PaginatedResponse<ClienteListItem>> {
    const searchParams = new URLSearchParams();
    
    if (params?.dias) searchParams.set('dias', params.dias.toString());
    if (params?.page) searchParams.set('page', params.page.toString());
    if (params?.limit) searchParams.set('limit', params.limit.toString());

    const query = searchParams.toString();
    return await this.request<PaginatedResponse<ClienteListItem>>(`/clientes/sin-actividad${query ? `?${query}` : ''}`);
  }

  async getEstadisticas(): Promise<ClienteEstadisticas> {
    return await this.request<ClienteEstadisticas>('/clientes/estadisticas/credito');
  }

  // Get active sucursales for selects
  async getSucursales(): Promise<Sucursal[]> {
    return await this.request<Sucursal[]>('/branches/?is_active=true');
  }
}

export const clientesAPI = new ClientesAPI();
