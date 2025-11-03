<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { X, Plus, Trash2, AlertTriangle, CheckCircle, Save, CreditCard } from 'lucide-svelte';
  import {
    type TransaccionCreate,
    type TransaccionDetalleCreate,
    type TipoTransaccion,
    type OrigenTransaccion,
    type ReferenciaTransaccion,
    type MonedaTransaccion,
    type MovimientoInventario,
    transaccionesAPI,
    validateTransaccionCreate,
    generateIdempotencyKey
  } from '../../lib/api/transacciones';
  import { notifications } from '../../lib/stores/notifications';
  import { formatPrecio } from '../../lib/utils/currency';
  import CurrencyInput from '../shared/CurrencyInput.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let show: boolean = false;

  const dispatch = createEventDispatcher<{
    close: void;
    created: { transaccion: any };
  }>();

  let loading = false;
  let validating = false;
  let currentStep = 1;
  let idempotencyKey = '';

  // Form data
  let formData: TransaccionCreate = {
    tipo: 'ingreso',
    sucursal_id: 1,
    monto_total: 0,
    moneda: 'GTQ',
    origen: 'caja',
    detalles: []
  };

  // String versions for CurrencyInput components
  let montoTotalStr = '0.00';

  // Validation errors
  let errors: Record<string, string> = {};
  let warnings: string[] = [];

  // Detail editing
  let newDetalle: Partial<TransaccionDetalleCreate> = {
    concepto: '',
    movimiento_inventario: 'ninguno',
    cantidad: 1,
    precio_unitario: 0,
    subtotal: 0,
    impuesto: 0,
    total_linea: 0
  };

  // String versions for CurrencyInput components in details
  let precioUnitarioStr = '0.00';
  let impuestoStr = '0.00';

  // Options for selects
  const tipoOptions: { value: TipoTransaccion; label: string; description: string }[] = [
    { value: 'ingreso', label: 'Ingreso', description: 'Entrada de dinero a caja' },
    { value: 'egreso', label: 'Egreso', description: 'Salida de dinero de caja' },
    { value: 'transferencia', label: 'Transferencia', description: 'Transferencia entre cajas' },
    { value: 'venta', label: 'Venta', description: 'Venta a cliente' },
    { value: 'compra', label: 'Compra', description: 'Compra a proveedor' },
    { value: 'ajuste_inventario', label: 'Ajuste Inventario', description: 'Ajuste de inventario' },
    { value: 'devolucion', label: 'Devolución', description: 'Devolución de producto' }
  ];

  const origenOptions: { value: OrigenTransaccion; label: string }[] = [
    { value: 'caja', label: 'Caja' },
    { value: 'banco', label: 'Banco' },
    { value: 'sistema', label: 'Sistema' }
  ];

  const monedaOptions: { value: MonedaTransaccion; label: string }[] = [
    { value: 'GTQ', label: 'Quetzales (GTQ)' },
    { value: 'USD', label: 'Dólares (USD)' }
  ];

  const referenciaOptions: { value: ReferenciaTransaccion; label: string }[] = [
    { value: 'pedido', label: 'Pedido' },
    { value: 'factura_compra', label: 'Factura de Compra' },
    { value: 'factura_venta', label: 'Factura de Venta' },
    { value: 'ajuste', label: 'Ajuste' },
    { value: 'otro', label: 'Otro' }
  ];

  const movimientoInventarioOptions: { value: MovimientoInventario; label: string }[] = [
    { value: 'ninguno', label: 'Sin movimiento' },
    { value: 'ingreso', label: 'Ingreso a inventario' },
    { value: 'egreso', label: 'Egreso de inventario' }
  ];

  // Data for async selects (to be populated)
  let sucursales: any[] = [];
  let cajas: any[] = [];
  let clientes: any[] = [];
  let proveedores: any[] = [];
  let productos: any[] = [];

  onMount(() => {
    if (show) {
      initializeForm();
      loadInitialData();
    }
  });

  $: if (show && !idempotencyKey) {
    idempotencyKey = generateIdempotencyKey();
  }

  function initializeForm() {
    formData = {
      tipo: 'ingreso',
      sucursal_id: 1,
      monto_total: 0,
      moneda: 'GTQ',
      origen: 'caja',
      detalles: []
    };
    errors = {};
    warnings = [];
    currentStep = 1;
    newDetalle = {
      concepto: '',
      movimiento_inventario: 'ninguno',
      cantidad: 1,
      precio_unitario: 0,
      subtotal: 0,
      impuesto: 0,
      total_linea: 0
    };

    // Reset string versions
    montoTotalStr = '0.00';
    precioUnitarioStr = '0.00';
    impuestoStr = '0.00';
  }

  async function loadInitialData() {
    try {
      // Load data for selects
      [sucursales, cajas] = await Promise.all([
        transaccionesAPI.getSucursales(),
        transaccionesAPI.getCajas()
      ]);
    } catch (error) {
      console.error('Error loading initial data:', error);
    }
  }

  function handleClose() {
    if (!loading) {
      dispatch('close');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !loading) {
      handleClose();
    }
    if (event.ctrlKey && event.key === 's') {
      event.preventDefault();
      handleSave();
    }
  }

  // Business rule validation
  function validateBusinessRules(): string[] {
    const businessWarnings: string[] = [];

    // Validate based on transaction type
    if (formData.tipo === 'transferencia') {
      if (!formData.caja_origen_id || !formData.caja_destino_id) {
        errors.caja_destino_id = 'Transferencia requiere caja origen y destino';
      } else if (formData.caja_origen_id === formData.caja_destino_id) {
        errors.caja_destino_id = 'Caja origen y destino deben ser diferentes';
      }
    }

    if (['venta', 'devolucion'].includes(formData.tipo) && !formData.cliente_id) {
      businessWarnings.push('Se recomienda seleccionar un cliente para ventas y devoluciones');
    }

    if (formData.tipo === 'compra' && !formData.proveedor_id) {
      errors.proveedor_id = 'Compra requiere un proveedor';
    }

    if (formData.moneda !== 'GTQ' && !formData.tipo_cambio) {
      errors.tipo_cambio = 'Tipo de cambio requerido para moneda diferente a GTQ';
    }

    // Validate details consistency
    if (formData.detalles && formData.detalles.length > 0) {
      const totalDetalles = calculateDetailsTotal();
      const diferencia = Math.abs(formData.monto_total - totalDetalles);
      if (diferencia > 0.01) {
        businessWarnings.push(`La suma de detalles (${formatPrecio(totalDetalles)}) no coincide exactamente con el monto total (${formatPrecio(formData.monto_total)})`);
      }
    }

    return businessWarnings;
  }

  async function validateWithBackend() {
    if (!formData.caja_origen_id && !['transferencia', 'ingreso', 'egreso', 'venta'].includes(formData.tipo)) {
      return;
    }

    validating = true;
    try {
      // Check if box is open
      if (formData.caja_origen_id) {
        // TODO: Implement box status check
        // const cajaStatus = await transaccionesAPI.getCajaStatus(formData.caja_origen_id);
        // if (!cajaStatus.is_open) {
        //   warnings.push('La caja origen no está abierta');
        // }
      }

      // Check balance for transfers and expenses
      if (['transferencia', 'egreso'].includes(formData.tipo) && formData.caja_origen_id) {
        try {
          const saldo = await transaccionesAPI.getSaldoCaja(formData.caja_origen_id);
          if (saldo.saldo < formData.monto_total) {
            warnings.push(`Saldo insuficiente en caja origen. Disponible: ${formatPrecio(saldo.saldo)} ${saldo.moneda}`);
          }
        } catch (error) {
          console.warn('Could not check balance:', error);
        }
      }

      // Validate transfer
      if (formData.tipo === 'transferencia' && formData.caja_origen_id && formData.caja_destino_id) {
        try {
          const validacion = await transaccionesAPI.validateTransferencia(
            formData.caja_origen_id,
            formData.caja_destino_id,
            formData.monto_total
          );
          if (!validacion.es_valida) {
            warnings.push(validacion.mensaje);
          }
        } catch (error) {
          console.warn('Could not validate transfer:', error);
        }
      }

      // Check stock for products with inventory movement
      for (const detalle of formData.detalles || []) {
        if (detalle.producto_id && detalle.movimiento_inventario === 'egreso') {
          try {
            const stock = await transaccionesAPI.getStockProducto(detalle.producto_id, detalle.bodega_id);
            if (stock.stock_disponible < detalle.cantidad) {
              warnings.push(`Stock insuficiente para producto ${detalle.producto_id}. Disponible: ${stock.stock_disponible}`);
            }
          } catch (error) {
            console.warn('Could not check stock:', error);
          }
        }
      }
    } finally {
      validating = false;
    }
  }

  // Detail management
  function calculateDetailsTotal(): number {
    return (formData.detalles || []).reduce((sum, detalle) => sum + detalle.total_linea, 0);
  }

  function recalculateDetalle() {
    if (!newDetalle.cantidad || !newDetalle.precio_unitario) return;

    newDetalle.subtotal = newDetalle.cantidad * newDetalle.precio_unitario;
    newDetalle.total_linea = newDetalle.subtotal + (newDetalle.impuesto || 0);
  }

  function addDetalle() {
    if (!newDetalle.concepto || !newDetalle.cantidad || !newDetalle.precio_unitario) {
      notifications.add({ type: 'error', message: 'Complete todos los campos del detalle' });
      return;
    }

    recalculateDetalle();

    const detalle: TransaccionDetalleCreate = {
      concepto: newDetalle.concepto!,
      producto_id: newDetalle.producto_id,
      bodega_id: newDetalle.bodega_id,
      movimiento_inventario: newDetalle.movimiento_inventario!,
      cantidad: newDetalle.cantidad!,
      precio_unitario: newDetalle.precio_unitario!,
      subtotal: newDetalle.subtotal!,
      impuesto: newDetalle.impuesto || 0,
      total_linea: newDetalle.total_linea!,
      notas: newDetalle.notas
    };

    formData.detalles = [...(formData.detalles || []), detalle];

    // Reset new detail form
    newDetalle = {
      concepto: '',
      movimiento_inventario: 'ninguno',
      cantidad: 1,
      precio_unitario: 0,
      subtotal: 0,
      impuesto: 0,
      total_linea: 0
    };

    // Reset string versions
    precioUnitarioStr = '0.00';
    impuestoStr = '0.00';

    // Update total if auto-calculate is enabled
    updateTotalFromDetails();
  }

  function removeDetalle(index: number) {
    formData.detalles = formData.detalles?.filter((_, i) => i !== index) || [];
    updateTotalFromDetails();
  }

  function updateTotalFromDetails() {
    const total = calculateDetailsTotal();
    if (total > 0) {
      formData.monto_total = total;
    }
  }

  // Form submission
  async function handleSave(andConfirm: boolean = false) {
    if (loading) return;

    // Client-side validation
    const validation = validateTransaccionCreate(formData);
    if (!validation.isValid) {
      errors = validation.errors;
      notifications.add({ type: 'error', message: 'Corrija los errores en el formulario' });
      return;
    }

    // Business rules validation
    warnings = validateBusinessRules();
    if (Object.keys(errors).length > 0) {
      notifications.add({ type: 'error', message: 'Corrija los errores en el formulario' });
      return;
    }

    // Backend validation
    await validateWithBackend();

    loading = true;
    try {
      const transaccion = await transaccionesAPI.create(formData, { idempotencyKey });

      notifications.add({
        type: 'success',
        message: `Transacción ${transaccion.numero_transaccion} creada correctamente`
      });

      if (andConfirm) {
        try {
          const confirmedTransaccion = await transaccionesAPI.confirm(transaccion.id, { idempotencyKey });
          notifications.add({
            type: 'success',
            message: `Transacción ${confirmedTransaccion.numero_transaccion} confirmada`
          });
          dispatch('created', { transaccion: confirmedTransaccion });
        } catch (confirmError) {
          console.error('Error confirming transaction:', confirmError);
          notifications.add({
            type: 'warning',
            message: 'Transacción creada pero no se pudo confirmar automáticamente'
          });
          dispatch('created', { transaccion });
        }
      } else {
        dispatch('created', { transaccion });
      }

      handleClose();
    } catch (error: any) {
      console.error('Error creating transaction:', error);

      if (error.fieldErrors) {
        errors = Object.fromEntries(
          Object.entries(error.fieldErrors).map(([key, messages]: [string, any]) => [
            key,
            Array.isArray(messages) ? messages[0] : messages
          ])
        );
      }

      notifications.add({
        type: 'error',
        message: error.message || 'Error al crear la transacción'
      });
    } finally {
      loading = false;
    }
  }

  // Watchers for dependent fields
  $: if (formData.tipo) {
    // Clear dependent fields when type changes
    if (formData.tipo !== 'transferencia') {
      formData.caja_destino_id = undefined;
    }
    if (!['venta', 'devolucion'].includes(formData.tipo)) {
      formData.cliente_id = undefined;
    }
    if (formData.tipo !== 'compra') {
      formData.proveedor_id = undefined;
    }

    // Reload warnings
    warnings = validateBusinessRules();
  }

  $: if (formData.sucursal_id) {
    // Reload cajas for selected sucursal
    loadCajasForSucursal(formData.sucursal_id);
  }

  $: recalculateDetalle();

  async function loadCajasForSucursal(sucursalId: number) {
    try {
      cajas = await transaccionesAPI.getCajas(sucursalId);
    } catch (error) {
      console.error('Error loading cajas:', error);
    }
  }

  // Handle currency input changes
  function handleMontoTotalChange(event: CustomEvent<string>) {
    const value = parseFloat(event.detail) || 0;
    formData.monto_total = value;
  }

  function handlePrecioUnitarioChange(event: CustomEvent<string>) {
    const value = parseFloat(event.detail) || 0;
    newDetalle.precio_unitario = value;
    recalculateDetalle();
  }

  function handleImpuestoChange(event: CustomEvent<string>) {
    const value = parseFloat(event.detail) || 0;
    newDetalle.impuesto = value;
    recalculateDetalle();
  }
</script>

<!-- Modal -->
{#if show}
  <div
    class="fixed inset-0 z-50 overflow-y-auto"
    on:keydown={handleKeydown}
    role="dialog"
    aria-modal="true"
    aria-labelledby="modal-title"
  >
    <!-- Backdrop -->
    <div class="flex items-end justify-center min-h-screen pt-4 px-4 pb-20 text-center sm:block sm:p-0">
      <div class="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

      <!-- Modal Content -->
      <div class="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-4xl sm:w-full">
        <!-- Header -->
        <div class="bg-white px-6 py-4 border-b border-gray-200">
          <div class="flex items-center justify-between">
            <h3 id="modal-title" class="text-lg font-semibold text-gray-900">
              Nueva Transacción
            </h3>
            <button
              type="button"
              on:click={handleClose}
              disabled={loading}
              class="rounded-md text-gray-400 hover:text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <X class="h-6 w-6" />
            </button>
          </div>

          <!-- Progress Steps -->
          <div class="mt-4">
            <div class="flex items-center">
              <div class="flex items-center text-sm">
                <span class="flex items-center justify-center w-8 h-8 rounded-full {currentStep === 1 ? 'bg-blue-600 text-white' : 'bg-gray-300 text-gray-600'}">
                  1
                </span>
                <span class="ml-2 text-gray-700">Encabezado</span>
              </div>
              <div class="flex-1 mx-4 h-px bg-gray-300"></div>
              <div class="flex items-center text-sm">
                <span class="flex items-center justify-center w-8 h-8 rounded-full {currentStep === 2 ? 'bg-blue-600 text-white' : 'bg-gray-300 text-gray-600'}">
                  2
                </span>
                <span class="ml-2 text-gray-700">Detalles</span>
              </div>
              <div class="flex-1 mx-4 h-px bg-gray-300"></div>
              <div class="flex items-center text-sm">
                <span class="flex items-center justify-center w-8 h-8 rounded-full {currentStep === 3 ? 'bg-blue-600 text-white' : 'bg-gray-300 text-gray-600'}">
                  3
                </span>
                <span class="ml-2 text-gray-700">Resumen</span>
              </div>
            </div>
          </div>

          <!-- Warnings -->
          {#if warnings.length > 0}
            <div class="mt-4 bg-yellow-50 border-l-4 border-yellow-400 p-4">
              <div class="flex">
                <div class="flex-shrink-0">
                  <AlertTriangle class="h-5 w-5 text-yellow-400" />
                </div>
                <div class="ml-3">
                  <h3 class="text-sm font-medium text-yellow-800">Advertencias</h3>
                  <ul class="mt-2 text-sm text-yellow-700 space-y-1">
                    {#each warnings as warning}
                      <li>• {warning}</li>
                    {/each}
                  </ul>
                </div>
              </div>
            </div>
          {/if}
        </div>

        <!-- Content -->
        <div class="bg-white px-6 py-4 max-h-96 overflow-y-auto">
          {#if currentStep === 1}
            <!-- Step 1: Header Information -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              <!-- Transaction Type -->
              <div class="md:col-span-2">
                <label for="tipo" class="block text-sm font-medium text-gray-700 mb-2">
                  Tipo de Transacción *
                </label>
                <select
                  id="tipo"
                  bind:value={formData.tipo}
                  class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                  class:border-red-300={errors.tipo}
                  required
                >
                  {#each tipoOptions as option}
                    <option value={option.value}>{option.label} - {option.description}</option>
                  {/each}
                </select>
                {#if errors.tipo}
                  <p class="mt-1 text-sm text-red-600">{errors.tipo}</p>
                {/if}
              </div>

              <!-- Sucursal -->
              <div>
                <label for="sucursal" class="block text-sm font-medium text-gray-700 mb-2">
                  Sucursal *
                </label>
                <select
                  id="sucursal"
                  bind:value={formData.sucursal_id}
                  class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                  class:border-red-300={errors.sucursal_id}
                  required
                >
                  {#each sucursales as sucursal}
                    <option value={sucursal.id}>{sucursal.name}</option>
                  {/each}
                </select>
                {#if errors.sucursal_id}
                  <p class="mt-1 text-sm text-red-600">{errors.sucursal_id}</p>
                {/if}
              </div>

              <!-- Origin -->
              <div>
                <label for="origen" class="block text-sm font-medium text-gray-700 mb-2">
                  Origen
                </label>
                <select
                  id="origen"
                  bind:value={formData.origen}
                  class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                >
                  {#each origenOptions as option}
                    <option value={option.value}>{option.label}</option>
                  {/each}
                </select>
              </div>

              <!-- Caja Origen (conditional) -->
              {#if ['ingreso', 'egreso', 'transferencia', 'venta'].includes(formData.tipo)}
                <div>
                  <label for="caja-origen" class="block text-sm font-medium text-gray-700 mb-2">
                    Caja Origen {formData.tipo === 'transferencia' ? '*' : ''}
                  </label>
                  <select
                    id="caja-origen"
                    bind:value={formData.caja_origen_id}
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                    class:border-red-300={errors.caja_origen_id}
                  >
                    <option value={undefined}>Seleccione una caja</option>
                    {#each cajas as caja}
                      <option value={caja.id}>{caja.codigo} - {caja.nombre}</option>
                    {/each}
                  </select>
                  {#if errors.caja_origen_id}
                    <p class="mt-1 text-sm text-red-600">{errors.caja_origen_id}</p>
                  {/if}
                </div>
              {/if}

              <!-- Caja Destino (for transfers) -->
              {#if formData.tipo === 'transferencia'}
                <div>
                  <label for="caja-destino" class="block text-sm font-medium text-gray-700 mb-2">
                    Caja Destino *
                  </label>
                  <select
                    id="caja-destino"
                    bind:value={formData.caja_destino_id}
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                    class:border-red-300={errors.caja_destino_id}
                  >
                    <option value={undefined}>Seleccione una caja</option>
                    {#each cajas.filter(c => c.id !== formData.caja_origen_id) as caja}
                      <option value={caja.id}>{caja.codigo} - {caja.nombre}</option>
                    {/each}
                  </select>
                  {#if errors.caja_destino_id}
                    <p class="mt-1 text-sm text-red-600">{errors.caja_destino_id}</p>
                  {/if}
                </div>
              {/if}

              <!-- Currency and Exchange Rate -->
              <div>
                <label for="moneda" class="block text-sm font-medium text-gray-700 mb-2">
                  Moneda
                </label>
                <select
                  id="moneda"
                  bind:value={formData.moneda}
                  class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                >
                  {#each monedaOptions as option}
                    <option value={option.value}>{option.label}</option>
                  {/each}
                </select>
              </div>

              {#if formData.moneda !== 'GTQ'}
                <div>
                  <label for="tipo-cambio" class="block text-sm font-medium text-gray-700 mb-2">
                    Tipo de Cambio *
                  </label>
                  <input
                    id="tipo-cambio"
                    type="number"
                    step="0.0001"
                    min="0"
                    bind:value={formData.tipo_cambio}
                    class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                    class:border-red-300={errors.tipo_cambio}
                    placeholder="7.8500"
                  />
                  {#if errors.tipo_cambio}
                    <p class="mt-1 text-sm text-red-600">{errors.tipo_cambio}</p>
                  {/if}
                </div>
              {/if}

              <!-- Total Amount -->
              <div class="md:col-span-2">
                <CurrencyInput
                  bind:value={montoTotalStr}
                  label="Monto Total *"
                  required
                  min="0.01"
                  error={errors.monto_total}
                  on:change={handleMontoTotalChange}
                />
              </div>

              <!-- Description -->
              <div class="md:col-span-2">
                <label for="descripcion" class="block text-sm font-medium text-gray-700 mb-2">
                  Descripción
                </label>
                <textarea
                  id="descripcion"
                  bind:value={formData.descripcion}
                  rows="3"
                  class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                  placeholder="Descripción de la transacción..."
                ></textarea>
              </div>
            </div>
          {:else if currentStep === 2}
            <!-- Step 2: Details -->
            <div class="space-y-6">
              <!-- Add New Detail -->
              <div class="bg-gray-50 p-4 rounded-lg">
                <h4 class="text-md font-medium text-gray-900 mb-4 flex items-center">
                  <Plus class="h-4 w-4 mr-2" />
                  Agregar Detalle
                </h4>
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div class="md:col-span-3">
                    <label for="detalle-concepto" class="block text-sm font-medium text-gray-700 mb-2">
                      Concepto *
                    </label>
                    <input
                      id="detalle-concepto"
                      type="text"
                      bind:value={newDetalle.concepto}
                      class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                      placeholder="Concepto del detalle..."
                    />
                  </div>

                  <div>
                    <label for="detalle-movimiento" class="block text-sm font-medium text-gray-700 mb-2">
                      Movimiento Inventario
                    </label>
                    <select
                      id="detalle-movimiento"
                      bind:value={newDetalle.movimiento_inventario}
                      class="block w-full border border-gray-300 rounded-md px-3 py-2 bg-white focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                    >
                      {#each movimientoInventarioOptions as option}
                        <option value={option.value}>{option.label}</option>
                      {/each}
                    </select>
                  </div>

                  <div>
                    <label for="detalle-cantidad" class="block text-sm font-medium text-gray-700 mb-2">
                      Cantidad *
                    </label>
                    <input
                      id="detalle-cantidad"
                      type="number"
                      step="0.001"
                      min="0"
                      bind:value={newDetalle.cantidad}
                      class="block w-full border border-gray-300 rounded-md px-3 py-2 focus:ring-1 focus:ring-blue-500 focus:border-blue-500"
                    />
                  </div>

                  <div>
                    <CurrencyInput
                      bind:value={precioUnitarioStr}
                      label="Precio Unitario *"
                      required
                      min="0"
                      on:change={handlePrecioUnitarioChange}
                    />
                  </div>

                  <div class="md:col-span-3">
                    <div class="grid grid-cols-3 gap-4">
                      <div>
                        <label class="block text-sm font-medium text-gray-700 mb-2">Subtotal</label>
                        <div class="block w-full px-3 py-2 bg-gray-50 border border-gray-200 rounded-md text-gray-700">
                          {formatPrecio(newDetalle.subtotal || 0)}
                        </div>
                      </div>
                      <div>
                        <CurrencyInput
                          bind:value={impuestoStr}
                          label="Impuesto"
                          min="0"
                          on:change={handleImpuestoChange}
                        />
                      </div>
                      <div>
                        <label class="block text-sm font-medium text-gray-700 mb-2">Total Línea</label>
                        <div class="block w-full px-3 py-2 bg-blue-50 border border-blue-200 rounded-md text-blue-700 font-medium">
                          {formatPrecio(newDetalle.total_linea || 0)}
                        </div>
                      </div>
                    </div>
                  </div>

                  <div class="md:col-span-3">
                    <button
                      type="button"
                      on:click={addDetalle}
                      class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                    >
                      <Plus class="h-4 w-4 mr-2" />
                      Agregar Detalle
                    </button>
                  </div>
                </div>
              </div>

              <!-- Details List -->
              {#if formData.detalles && formData.detalles.length > 0}
                <div>
                  <h4 class="text-md font-medium text-gray-900 mb-4">Detalles de la Transacción</h4>
                  <div class="overflow-x-auto">
                    <table class="min-w-full divide-y divide-gray-200">
                      <thead class="bg-gray-50">
                        <tr>
                          <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Concepto</th>
                          <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Movimiento</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Cantidad</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">P. Unit.</th>
                          <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">Total</th>
                          <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">Acción</th>
                        </tr>
                      </thead>
                      <tbody class="bg-white divide-y divide-gray-200">
                        {#each formData.detalles as detalle, index}
                          <tr>
                            <td class="px-4 py-3 text-sm text-gray-900">{detalle.concepto}</td>
                            <td class="px-4 py-3 text-sm">
                              {#if detalle.movimiento_inventario === 'ingreso'}
                                <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                                  Ingreso
                                </span>
                              {:else if detalle.movimiento_inventario === 'egreso'}
                                <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                                  Egreso
                                </span>
                              {:else}
                                <span class="text-gray-400">-</span>
                              {/if}
                            </td>
                            <td class="px-4 py-3 text-sm text-right text-gray-900">{detalle.cantidad}</td>
                            <td class="px-4 py-3 text-sm text-right text-gray-900">{formatPrecio(detalle.precio_unitario)}</td>
                            <td class="px-4 py-3 text-sm text-right font-medium text-gray-900">{formatPrecio(detalle.total_linea)}</td>
                            <td class="px-4 py-3 text-center">
                              <button
                                type="button"
                                on:click={() => removeDetalle(index)}
                                class="text-red-600 hover:text-red-900 p-1 rounded-md hover:bg-red-50"
                                title="Eliminar detalle"
                              >
                                <Trash2 class="h-4 w-4" />
                              </button>
                            </td>
                          </tr>
                        {/each}
                      </tbody>
                      <tfoot class="bg-gray-50">
                        <tr>
                          <td colspan="4" class="px-4 py-3 text-sm font-medium text-gray-900 text-right">Total Detalles:</td>
                          <td class="px-4 py-3 text-sm font-bold text-right text-blue-600">{formatPrecio(calculateDetailsTotal())}</td>
                          <td class="px-4 py-3"></td>
                        </tr>
                      </tfoot>
                    </table>
                  </div>
                </div>
              {/if}
            </div>
          {:else if currentStep === 3}
            <!-- Step 3: Summary -->
            <div class="space-y-6">
              <div class="bg-blue-50 p-4 rounded-lg">
                <h4 class="text-md font-medium text-gray-900 mb-4 flex items-center">
                  <CreditCard class="h-4 w-4 mr-2" />
                  Resumen de la Transacción
                </h4>
                <div class="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span class="text-gray-500">Tipo:</span>
                    <span class="ml-2 font-medium">{formData.tipo}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Monto Total:</span>
                    <span class="ml-2 font-bold text-blue-600">{formatPrecio(formData.monto_total)} {formData.moneda}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Sucursal:</span>
                    <span class="ml-2 font-medium">Sucursal {formData.sucursal_id}</span>
                  </div>
                  <div>
                    <span class="text-gray-500">Origen:</span>
                    <span class="ml-2 font-medium">{formData.origen}</span>
                  </div>
                  {#if formData.detalles && formData.detalles.length > 0}
                    <div class="col-span-2">
                      <span class="text-gray-500">Detalles:</span>
                      <span class="ml-2 font-medium">{formData.detalles.length} item(s)</span>
                    </div>
                  {/if}
                </div>
              </div>

              {#if validating}
                <div class="flex items-center justify-center py-4">
                  <LoadingSpinner />
                  <span class="ml-2 text-sm text-gray-600">Validando transacción...</span>
                </div>
              {/if}
            </div>
          {/if}
        </div>

        <!-- Footer -->
        <div class="bg-gray-50 px-6 py-4 flex justify-between items-center">
          <div class="flex gap-2">
            {#if currentStep > 1}
              <button
                type="button"
                on:click={() => currentStep--}
                disabled={loading}
                class="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Anterior
              </button>
            {/if}
          </div>

          <div class="flex gap-2">
            {#if currentStep < 3}
              <button
                type="button"
                on:click={() => currentStep++}
                disabled={loading}
                class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Siguiente
              </button>
            {:else}
              <button
                type="button"
                on:click={() => handleSave(false)}
                disabled={loading}
                class="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {#if loading}
                  <LoadingSpinner />
                {:else}
                  <Save class="h-4 w-4 mr-2" />
                {/if}
                Guardar
              </button>

              <button
                type="button"
                on:click={() => handleSave(true)}
                disabled={loading || warnings.length > 0}
                class="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
                title={warnings.length > 0 ? 'Resuelva las advertencias antes de confirmar' : ''}
              >
                {#if loading}
                  <LoadingSpinner />
                {:else}
                  <CheckCircle class="h-4 w-4 mr-2" />
                {/if}
                Guardar y Confirmar
              </button>
            {/if}
          </div>
        </div>
      </div>
    </div>
  </div>
{/if}

<style>
  /* Smooth step transitions */
  .transition-all {
    transition: all 0.3s ease-in-out;
  }

  /* Focus styles for accessibility */
  button:focus,
  select:focus,
  input:focus,
  textarea:focus {
    outline: 2px solid #3b82f6;
    outline-offset: 2px;
  }
</style>