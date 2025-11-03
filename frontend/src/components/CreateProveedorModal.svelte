<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { X, Plus, Trash2, Shuffle } from 'lucide-svelte';
  import { proveedoresAPI, type ProveedorCreate, type ProveedorContacto, type ProveedorDireccion, type ProveedorBanco } from '../lib/api/proveedores';
  import { branchesAPI } from '../lib/api/branches';
  import { notifications } from '../lib/stores/notifications';

  const dispatch = createEventDispatcher();

  let loading = false;
  let activeTab = 'general';
  let sucursales: any[] = [];

  // Form data
  let formData: ProveedorCreate = {
    codigo: '',
    nombre_legal: '',
    nombre_comercial: '',
    nit: '',
    tipo_persona: 'juridica',
    email: '',
    telefono: '',
    website: '',
    categoria: 'distribuidor',
    pais: 'Guatemala',
    departamento: '',
    municipio: '',
    direccion: '',
    observaciones: '',
    activo: true,
    credito_habilitado: false,
    dias_credito: undefined,
    limite_credito: undefined,
    termino_pago: 'contado',
    metodo_pago_preferido: 'efectivo',
    contactos: [],
    direcciones: [],
    bancos: []
  };

  // Validation
  let errors: Record<string, string> = {};

  // Load sucursales on mount
  async function loadSucursales() {
    try {
      const response = await branchesAPI.getAll();
      sucursales = response.items || [];
    } catch (error) {
      console.error('Error loading sucursales:', error);
    }
  }

  loadSucursales();

  // Generate code
  function generateCodigo() {
    formData.codigo = proveedoresAPI.generateCodigo();
  }

  // Validation functions
  function validateRequired(field: string, value: any): boolean {
    if (!value || (typeof value === 'string' && value.trim() === '')) {
      errors[field] = 'Este campo es requerido';
      return false;
    }
    delete errors[field];
    return true;
  }

  function validateNIT(nit: string): boolean {
    if (!nit) {
      errors.nit = 'El NIT es requerido';
      return false;
    }
    
    if (!proveedoresAPI.validateNIT(nit)) {
      errors.nit = 'Formato de NIT inválido. Debe ser: 1234567-8 o CF';
      return false;
    }
    
    delete errors.nit;
    return true;
  }

  function validatePhone(phone: string): boolean {
    if (phone && !proveedoresAPI.validatePhone(phone)) {
      errors.telefono = 'Formato de teléfono inválido. Debe ser: +502 1234 5678';
      return false;
    }
    delete errors.telefono;
    return true;
  }

  function validateEmail(email: string): boolean {
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errors.email = 'Formato de email inválido';
      return false;
    }
    delete errors.email;
    return true;
  }

  function validateWebsite(website: string): boolean {
    if (website && !/^https?:\/\/.+/.test(website)) {
      errors.website = 'La URL debe comenzar con http:// o https://';
      return false;
    }
    delete errors.website;
    return true;
  }

  function validateCredit(): boolean {
    if (formData.credito_habilitado) {
      if (!formData.dias_credito || formData.dias_credito < 1 || formData.dias_credito > 120) {
        errors.dias_credito = 'Los días de crédito deben estar entre 1 y 120';
        return false;
      }
      if (!formData.limite_credito || formData.limite_credito <= 0) {
        errors.limite_credito = 'El límite de crédito debe ser mayor a 0';
        return false;
      }
      formData.termino_pago = 'credito';
    }
    delete errors.dias_credito;
    delete errors.limite_credito;
    return true;
  }

  function validateContactos(): boolean {
    let hasError = false;
    let principalCount = 0;
    
    formData.contactos?.forEach((contacto, index) => {
      if (!contacto.nombre.trim()) {
        errors[`contacto_nombre_${index}`] = 'El nombre es requerido';
        hasError = true;
      }
      if (contacto.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contacto.email)) {
        errors[`contacto_email_${index}`] = 'Email inválido';
        hasError = true;
      }
      if (contacto.telefono && !proveedoresAPI.validatePhone(contacto.telefono)) {
        errors[`contacto_telefono_${index}`] = 'Teléfono inválido';
        hasError = true;
      }
      if (contacto.principal) {
        principalCount++;
      }
    });
    
    if (principalCount > 1) {
      errors.contactos_principal = 'Solo puede haber un contacto principal';
      hasError = true;
    } else {
      delete errors.contactos_principal;
    }
    
    return !hasError;
  }

  function validateDirecciones(): boolean {
    let hasError = false;
    
    formData.direcciones?.forEach((direccion, index) => {
      if (!direccion.etiqueta.trim()) {
        errors[`direccion_etiqueta_${index}`] = 'La etiqueta es requerida';
        hasError = true;
      }
      if (!direccion.linea1.trim()) {
        errors[`direccion_linea1_${index}`] = 'La dirección es requerida';
        hasError = true;
      }
    });
    
    return !hasError;
  }

  function validateBancos(): boolean {
    let hasError = false;
    
    formData.bancos?.forEach((banco, index) => {
      if (!banco.banco.trim()) {
        errors[`banco_banco_${index}`] = 'El nombre del banco es requerido';
        hasError = true;
      }
      if (!banco.numero_cuenta.trim()) {
        errors[`banco_numero_cuenta_${index}`] = 'El número de cuenta es requerido';
        hasError = true;
      }
      if (!banco.titular.trim()) {
        errors[`banco_titular_${index}`] = 'El titular es requerido';
        hasError = true;
      }
    });
    
    return !hasError;
  }

  function validateForm(): boolean {
    errors = {};
    
    let isValid = true;
    isValid = validateRequired('codigo', formData.codigo) && isValid;
    isValid = validateRequired('nombre_legal', formData.nombre_legal) && isValid;
    isValid = validateNIT(formData.nit) && isValid;
    isValid = validatePhone(formData.telefono || '') && isValid;
    isValid = validateEmail(formData.email || '') && isValid;
    isValid = validateWebsite(formData.website || '') && isValid;
    isValid = validateCredit() && isValid;
    isValid = validateContactos() && isValid;
    isValid = validateDirecciones() && isValid;
    isValid = validateBancos() && isValid;
    
    // Special validations for CF
    if (formData.nit === 'CF') {
      formData.tipo_persona = 'consumidor_final_excepcional';
      formData.termino_pago = 'contado';
      formData.credito_habilitado = false;
    }
    
    return isValid;
  }

  // Handle tipo_persona changes
  function handleTipoPersonaChange() {
    if (formData.tipo_persona === 'consumidor_final_excepcional') {
      formData.termino_pago = 'contado';
      formData.credito_habilitado = false;
    }
  }

  // Handle credit toggle
  function handleCreditoToggle() {
    if (!formData.credito_habilitado) {
      formData.dias_credito = undefined;
      formData.limite_credito = undefined;
      if (formData.termino_pago === 'credito') {
        formData.termino_pago = 'contado';
      }
    } else {
      formData.termino_pago = 'credito';
    }
  }

  // Contactos functions
  function addContacto() {
    if (!formData.contactos) formData.contactos = [];
    formData.contactos.push({
      nombre: '',
      cargo: '',
      email: '',
      telefono: '',
      whatsapp: false,
      notas: '',
      principal: formData.contactos.length === 0
    });
    formData.contactos = [...formData.contactos];
  }

  function removeContacto(index: number) {
    if (formData.contactos) {
      formData.contactos.splice(index, 1);
      formData.contactos = [...formData.contactos];
    }
  }

  function setPrincipalContacto(index: number) {
    if (formData.contactos) {
      formData.contactos.forEach((contacto, i) => {
        contacto.principal = i === index;
      });
      formData.contactos = [...formData.contactos];
    }
  }

  // Direcciones functions
  function addDireccion() {
    if (!formData.direcciones) formData.direcciones = [];
    formData.direcciones.push({
      etiqueta: '',
      pais: 'Guatemala',
      departamento: '',
      municipio: '',
      linea1: '',
      linea2: '',
      codigo_postal: '',
      es_facturacion: false,
      es_envio: false
    });
    formData.direcciones = [...formData.direcciones];
  }

  function removeDireccion(index: number) {
    if (formData.direcciones) {
      formData.direcciones.splice(index, 1);
      formData.direcciones = [...formData.direcciones];
    }
  }

  // Bancos functions
  function addBanco() {
    if (!formData.bancos) formData.bancos = [];
    formData.bancos.push({
      banco: '',
      tipo_cuenta: 'monetaria',
      numero_cuenta: '',
      titular: '',
      moneda: 'GTQ',
      swift: ''
    });
    formData.bancos = [...formData.bancos];
  }

  function removeBanco(index: number) {
    if (formData.bancos) {
      formData.bancos.splice(index, 1);
      formData.bancos = [...formData.bancos];
    }
  }

  // Submit form
  async function handleSubmit() {
    if (!validateForm() || loading) return;

    loading = true;
    try {
      const proveedor = await proveedoresAPI.create(formData);
      dispatch('created', proveedor);
      close();
    } catch (error) {
      console.error('Error creating proveedor:', error);
      notifications.add({
        type: 'error',
        message: error instanceof Error ? error.message : 'Error al crear el proveedor'
      });
    } finally {
      loading = false;
    }
  }

  function close() {
    dispatch('close');
  }
</script>

<div class="fixed inset-0 bg-gray-500 bg-opacity-75 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-6xl w-full max-h-[90vh] overflow-hidden flex flex-col">
    <!-- Header -->
    <div class="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
      <h3 class="text-lg font-medium text-gray-900">Crear Nuevo Proveedor</h3>
      <button
        on:click={close}
        class="text-gray-400 hover:text-gray-600"
      >
        <X class="h-6 w-6" />
      </button>
    </div>

    <!-- Tabs -->
    <div class="px-6 py-2 border-b border-gray-200">
      <nav class="flex space-x-4">
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'general' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'general'}
        >
          General
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'credito' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'credito'}
        >
          Crédito
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'contactos' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'contactos'}
        >
          Contactos {formData.contactos?.length ? `(${formData.contactos.length})` : ''}
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'direcciones' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'direcciones'}
        >
          Direcciones {formData.direcciones?.length ? `(${formData.direcciones.length})` : ''}
        </button>
        <button
          class="px-3 py-2 text-sm font-medium rounded-md {activeTab === 'bancos' ? 'bg-blue-100 text-blue-700' : 'text-gray-500 hover:text-gray-700'}"
          on:click={() => activeTab = 'bancos'}
        >
          Bancos {formData.bancos?.length ? `(${formData.bancos.length})` : ''}
        </button>
      </nav>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-y-auto p-6">
      <!-- General Tab -->
      {#if activeTab === 'general'}
        <div class="space-y-6">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
            <!-- Código -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Código <span class="text-red-500">*</span>
              </label>
              <div class="flex space-x-2">
                <input
                  type="text"
                  bind:value={formData.codigo}
                  class="flex-1 rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.codigo ? 'border-red-300' : ''}"
                  placeholder="PROV-202312-0001"
                />
                <button
                  type="button"
                  on:click={generateCodigo}
                  class="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
                  title="Generar código"
                >
                  <Shuffle class="h-4 w-4" />
                </button>
              </div>
              {#if errors.codigo}
                <p class="mt-1 text-sm text-red-600">{errors.codigo}</p>
              {/if}
            </div>

            <!-- Nombre Legal -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Nombre Legal <span class="text-red-500">*</span>
              </label>
              <input
                type="text"
                bind:value={formData.nombre_legal}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.nombre_legal ? 'border-red-300' : ''}"
                placeholder="Razón social completa"
              />
              {#if errors.nombre_legal}
                <p class="mt-1 text-sm text-red-600">{errors.nombre_legal}</p>
              {/if}
            </div>

            <!-- Nombre Comercial -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Nombre Comercial
              </label>
              <input
                type="text"
                bind:value={formData.nombre_comercial}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                placeholder="Nombre comercial (opcional)"
              />
            </div>

            <!-- NIT -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                NIT <span class="text-red-500">*</span>
              </label>
              <input
                type="text"
                bind:value={formData.nit}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.nit ? 'border-red-300' : ''}"
                placeholder="1234567-8 o CF"
              />
              <p class="mt-1 text-xs text-gray-500">Formato: 1234567-8 o CF para consumidor final</p>
              {#if errors.nit}
                <p class="mt-1 text-sm text-red-600">{errors.nit}</p>
              {/if}
            </div>

            <!-- Tipo de Persona -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Tipo de Persona <span class="text-red-500">*</span>
              </label>
              <select
                bind:value={formData.tipo_persona}
                on:change={handleTipoPersonaChange}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="individual">Individual</option>
                <option value="juridica">Jurídica</option>
                <option value="consumidor_final_excepcional">Consumidor Final Excepcional</option>
              </select>
            </div>

            <!-- Email -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Email
              </label>
              <input
                type="email"
                bind:value={formData.email}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.email ? 'border-red-300' : ''}"
                placeholder="contacto@proveedor.com"
              />
              {#if errors.email}
                <p class="mt-1 text-sm text-red-600">{errors.email}</p>
              {/if}
            </div>

            <!-- Teléfono -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Teléfono
              </label>
              <input
                type="tel"
                bind:value={formData.telefono}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.telefono ? 'border-red-300' : ''}"
                placeholder="+502 1234 5678"
              />
              <p class="mt-1 text-xs text-gray-500">Formato: +502 1234 5678</p>
              {#if errors.telefono}
                <p class="mt-1 text-sm text-red-600">{errors.telefono}</p>
              {/if}
            </div>

            <!-- Website -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Sitio Web
              </label>
              <input
                type="url"
                bind:value={formData.website}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.website ? 'border-red-300' : ''}"
                placeholder="https://www.proveedor.com"
              />
              {#if errors.website}
                <p class="mt-1 text-sm text-red-600">{errors.website}</p>
              {/if}
            </div>

            <!-- Categoría -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Categoría <span class="text-red-500">*</span>
              </label>
              <select
                bind:value={formData.categoria}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              >
                <option value="fabricante">Fabricante</option>
                <option value="distribuidor">Distribuidor</option>
                <option value="mayorista">Mayorista</option>
                <option value="servicios">Servicios</option>
                <option value="logistica">Logística</option>
                <option value="otro">Otro</option>
              </select>
            </div>

            <!-- País -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                País
              </label>
              <input
                type="text"
                bind:value={formData.pais}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              />
            </div>

            <!-- Departamento -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Departamento
              </label>
              <input
                type="text"
                bind:value={formData.departamento}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              />
            </div>

            <!-- Municipio -->
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Municipio
              </label>
              <input
                type="text"
                bind:value={formData.municipio}
                class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              />
            </div>
          </div>

          <!-- Dirección -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Dirección
            </label>
            <textarea
              bind:value={formData.direccion}
              rows="3"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              placeholder="Dirección completa del proveedor"
            ></textarea>
          </div>

          <!-- Observaciones -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Observaciones
            </label>
            <textarea
              bind:value={formData.observaciones}
              rows="3"
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
              placeholder="Notas adicionales sobre el proveedor"
            ></textarea>
          </div>

          <!-- Estado Activo -->
          <div class="flex items-center">
            <input
              type="checkbox"
              bind:checked={formData.activo}
              class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label class="ml-2 text-sm font-medium text-gray-700">
              Activo
            </label>
          </div>
        </div>
      {/if}

      <!-- Crédito Tab -->
      {#if activeTab === 'credito'}
        <div class="space-y-6">
          <!-- Crédito Habilitado -->
          <div class="flex items-center">
            <input
              type="checkbox"
              bind:checked={formData.credito_habilitado}
              on:change={handleCreditoToggle}
              disabled={formData.tipo_persona === 'consumidor_final_excepcional'}
              class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
            />
            <label class="ml-2 text-sm font-medium text-gray-700">
              Habilitar Crédito
            </label>
          </div>

          {#if formData.credito_habilitado}
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              <!-- Días de Crédito -->
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Días de Crédito <span class="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  bind:value={formData.dias_credito}
                  min="1"
                  max="120"
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.dias_credito ? 'border-red-300' : ''}"
                  placeholder="30"
                />
                <p class="mt-1 text-xs text-gray-500">Entre 1 y 120 días</p>
                {#if errors.dias_credito}
                  <p class="mt-1 text-sm text-red-600">{errors.dias_credito}</p>
                {/if}
              </div>

              <!-- Límite de Crédito -->
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">
                  Límite de Crédito (GTQ) <span class="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  bind:value={formData.limite_credito}
                  min="0"
                  step="0.01"
                  class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors.limite_credito ? 'border-red-300' : ''}"
                  placeholder="10000.00"
                />
                {#if errors.limite_credito}
                  <p class="mt-1 text-sm text-red-600">{errors.limite_credito}</p>
                {/if}
              </div>
            </div>
          {/if}

          <!-- Término de Pago -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Término de Pago <span class="text-red-500">*</span>
            </label>
            <select
              bind:value={formData.termino_pago}
              disabled={formData.credito_habilitado || formData.tipo_persona === 'consumidor_final_excepcional'}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            >
              <option value="contado">Contado</option>
              <option value="credito">Crédito</option>
              <option value="transferencia_anticipada">Transferencia Anticipada</option>
            </select>
          </div>

          <!-- Método de Pago Preferido -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Método de Pago Preferido
            </label>
            <select
              bind:value={formData.metodo_pago_preferido}
              class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            >
              <option value="efectivo">Efectivo</option>
              <option value="transferencia">Transferencia</option>
              <option value="tarjeta">Tarjeta</option>
              <option value="cheque">Cheque</option>
            </select>
          </div>
        </div>
      {/if}

      <!-- Contactos Tab -->
      {#if activeTab === 'contactos'}
        <div class="space-y-4">
          <div class="flex justify-between items-center">
            <h4 class="text-lg font-medium text-gray-900">Contactos</h4>
            <button
              type="button"
              on:click={addContacto}
              class="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
            >
              <Plus class="h-4 w-4 mr-2" />
              Agregar Contacto
            </button>
          </div>

          {#if errors.contactos_principal}
            <p class="text-sm text-red-600">{errors.contactos_principal}</p>
          {/if}

          {#if formData.contactos && formData.contactos.length > 0}
            <div class="space-y-4">
              {#each formData.contactos as contacto, index}
                <div class="border border-gray-200 rounded-lg p-4">
                  <div class="flex justify-between items-start mb-4">
                    <h5 class="font-medium text-gray-900">Contacto {index + 1}</h5>
                    <button
                      type="button"
                      on:click={() => removeContacto(index)}
                      class="text-red-600 hover:text-red-900"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                  
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Nombre <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={contacto.nombre}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`contacto_nombre_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`contacto_nombre_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`contacto_nombre_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Cargo</label>
                      <input
                        type="text"
                        bind:value={contacto.cargo}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Email</label>
                      <input
                        type="email"
                        bind:value={contacto.email}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`contacto_email_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`contacto_email_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`contacto_email_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Teléfono</label>
                      <input
                        type="tel"
                        bind:value={contacto.telefono}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`contacto_telefono_${index}`] ? 'border-red-300' : ''}"
                        placeholder="+502 1234 5678"
                      />
                      {#if errors[`contacto_telefono_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`contacto_telefono_${index}`]}</p>
                      {/if}
                    </div>
                  </div>
                  
                  <div class="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Notas</label>
                      <textarea
                        bind:value={contacto.notas}
                        rows="2"
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      ></textarea>
                    </div>
                    
                    <div class="flex flex-col space-y-2">
                      <div class="flex items-center">
                        <input
                          type="checkbox"
                          bind:checked={contacto.whatsapp}
                          class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                        />
                        <label class="ml-2 text-sm text-gray-700">Tiene WhatsApp</label>
                      </div>
                      
                      <div class="flex items-center">
                        <input
                          type="radio"
                          checked={contacto.principal}
                          on:change={() => setPrincipalContacto(index)}
                          name="principal"
                          class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300"
                        />
                        <label class="ml-2 text-sm text-gray-700">Contacto Principal</label>
                      </div>
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          {:else}
            <p class="text-sm text-gray-500 text-center py-4">No hay contactos agregados</p>
          {/if}
        </div>
      {/if}

      <!-- Direcciones Tab -->
      {#if activeTab === 'direcciones'}
        <div class="space-y-4">
          <div class="flex justify-between items-center">
            <h4 class="text-lg font-medium text-gray-900">Direcciones</h4>
            <button
              type="button"
              on:click={addDireccion}
              class="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
            >
              <Plus class="h-4 w-4 mr-2" />
              Agregar Dirección
            </button>
          </div>

          {#if formData.direcciones && formData.direcciones.length > 0}
            <div class="space-y-4">
              {#each formData.direcciones as direccion, index}
                <div class="border border-gray-200 rounded-lg p-4">
                  <div class="flex justify-between items-start mb-4">
                    <h5 class="font-medium text-gray-900">Dirección {index + 1}</h5>
                    <button
                      type="button"
                      on:click={() => removeDireccion(index)}
                      class="text-red-600 hover:text-red-900"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                  
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Etiqueta <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={direccion.etiqueta}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`direccion_etiqueta_${index}`] ? 'border-red-300' : ''}"
                        placeholder="Oficina principal, Bodega, etc."
                      />
                      {#if errors[`direccion_etiqueta_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`direccion_etiqueta_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">País</label>
                      <input
                        type="text"
                        bind:value={direccion.pais}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Departamento</label>
                      <input
                        type="text"
                        bind:value={direccion.departamento}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Municipio</label>
                      <input
                        type="text"
                        bind:value={direccion.municipio}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Dirección Línea 1 <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={direccion.linea1}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`direccion_linea1_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`direccion_linea1_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`direccion_linea1_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Dirección Línea 2</label>
                      <input
                        type="text"
                        bind:value={direccion.linea2}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Código Postal</label>
                      <input
                        type="text"
                        bind:value={direccion.codigo_postal}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      />
                    </div>
                  </div>
                  
                  <div class="mt-4 flex space-x-4">
                    <div class="flex items-center">
                      <input
                        type="checkbox"
                        bind:checked={direccion.es_facturacion}
                        class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                      />
                      <label class="ml-2 text-sm text-gray-700">Dirección de Facturación</label>
                    </div>
                    
                    <div class="flex items-center">
                      <input
                        type="checkbox"
                        bind:checked={direccion.es_envio}
                        class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                      />
                      <label class="ml-2 text-sm text-gray-700">Dirección de Envío</label>
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          {:else}
            <p class="text-sm text-gray-500 text-center py-4">No hay direcciones agregadas</p>
          {/if}
        </div>
      {/if}

      <!-- Bancos Tab -->
      {#if activeTab === 'bancos'}
        <div class="space-y-4">
          <div class="flex justify-between items-center">
            <h4 class="text-lg font-medium text-gray-900">Información Bancaria</h4>
            <button
              type="button"
              on:click={addBanco}
              class="inline-flex items-center px-3 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700"
            >
              <Plus class="h-4 w-4 mr-2" />
              Agregar Cuenta
            </button>
          </div>

          {#if formData.bancos && formData.bancos.length > 0}
            <div class="space-y-4">
              {#each formData.bancos as banco, index}
                <div class="border border-gray-200 rounded-lg p-4">
                  <div class="flex justify-between items-start mb-4">
                    <h5 class="font-medium text-gray-900">Cuenta {index + 1}</h5>
                    <button
                      type="button"
                      on:click={() => removeBanco(index)}
                      class="text-red-600 hover:text-red-900"
                    >
                      <Trash2 class="h-4 w-4" />
                    </button>
                  </div>
                  
                  <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Banco <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={banco.banco}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`banco_banco_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`banco_banco_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`banco_banco_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Tipo de Cuenta</label>
                      <select
                        bind:value={banco.tipo_cuenta}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      >
                        <option value="monetaria">Monetaria</option>
                        <option value="ahorro">Ahorro</option>
                        <option value="otro">Otro</option>
                      </select>
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Número de Cuenta <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={banco.numero_cuenta}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`banco_numero_cuenta_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`banco_numero_cuenta_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`banco_numero_cuenta_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">
                        Titular <span class="text-red-500">*</span>
                      </label>
                      <input
                        type="text"
                        bind:value={banco.titular}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 {errors[`banco_titular_${index}`] ? 'border-red-300' : ''}"
                      />
                      {#if errors[`banco_titular_${index}`]}
                        <p class="mt-1 text-sm text-red-600">{errors[`banco_titular_${index}`]}</p>
                      {/if}
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">Moneda</label>
                      <select
                        bind:value={banco.moneda}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                      >
                        <option value="GTQ">GTQ - Quetzales</option>
                        <option value="USD">USD - Dólares</option>
                      </select>
                    </div>
                    
                    <div>
                      <label class="block text-sm font-medium text-gray-700 mb-1">SWIFT/ABA</label>
                      <input
                        type="text"
                        bind:value={banco.swift}
                        class="block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                        placeholder="Opcional"
                      />
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          {:else}
            <p class="text-sm text-gray-500 text-center py-4">No hay cuentas bancarias agregadas</p>
          {/if}
        </div>
      {/if}
    </div>

    <!-- Footer -->
    <div class="px-6 py-4 bg-gray-50 border-t border-gray-200 flex justify-end space-x-3">
      <button
        type="button"
        on:click={close}
        class="px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
      >
        Cancelar
      </button>
      <button
        type="button"
        on:click={handleSubmit}
        disabled={loading}
        class="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
      >
        {#if loading}
          <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
        {/if}
        Crear Proveedor
      </button>
    </div>
  </div>
</div>