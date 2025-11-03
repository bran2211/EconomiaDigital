<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ArrowLeft,
    Save,
    Search,
    Trash2,
    User,
    Package,
    Calculator,
    AlertTriangle,
    Home,
    Lock
  } from 'lucide-svelte';
  import { ventasAPI, type VentaUpdate, type Cliente, type Producto, type VentaCompleta } from '../lib/api/ventas';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let ventaId: number | null = null;

  // Form data
  let ventaCompleta: VentaCompleta | null = null;
  let clienteId: number | null = null;
  let clienteNombre = '';
  let tipoVenta: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA' = 'CONTADO';
  let porcentajeImpuesto = 12.00;
  let observaciones = '';
  let detalles: any[] = [];

  // Search states
  let clienteSearch = '';
  let clienteResults: Cliente[] = [];
  let showClienteResults = false;
  let clienteSearchTimer: NodeJS.Timeout;

  let productoSearch = '';
  let productoResults: Producto[] = [];
  let showProductoResults = false;
  let productoSearchTimer: NodeJS.Timeout;

  // Form validation and state
  let loading = true;
  let saving = false;
  let canEdit = false;
  let errors: { [key: string]: string } = {};

  // Calculations
  let subtotal = 0;
  let totalDescuento = 0;
  let totalImpuesto = 0;
  let total = 0;

  const tipoVentaLabels = {
    CONTADO: 'Contado',
    CREDITO: 'Crédito',
    TRANSFERENCIA: 'Transferencia'
  };

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  };

  async function loadVenta() {
    if (!ventaId) {
      notifications.add({
        type: 'error',
        title: 'ID inválido',
        message: 'ID de venta no válido',
        duration: 5000
      });
      goBack();
      return;
    }

    loading = true;
    try {
      ventaCompleta = await ventasAPI.getVentaCompleta(ventaId);

      if (ventaCompleta.estado !== 'CREADO') {
        canEdit = false;
        notifications.add({
          type: 'warning',
          title: 'No editable',
          message: 'Solo se pueden editar ventas en estado CREADO',
          duration: 5000
        });
      } else {
        canEdit = true;
      }

      // Load form data from venta
      clienteId = ventaCompleta.cliente_id;
      clienteNombre = ventaCompleta.cliente_nombre || `Cliente #${ventaCompleta.cliente_id}`;
      clienteSearch = clienteNombre;
      tipoVenta = ventaCompleta.tipo_venta;
      porcentajeImpuesto = ventaCompleta.porcentaje_impuesto;
      observaciones = ventaCompleta.observaciones || '';

      // Load detalles with stock info
      detalles = await Promise.all(
        (ventaCompleta.detalles || []).map(async (detalle) => {
          try {
            // Get current product info for stock validation
            const productos = await ventasAPI.searchProductos(detalle.descripcion_producto);
            const producto = productos.find(p => p.id === detalle.producto_id);

            return {
              ...detalle,
              stock_disponible: producto?.stock_disponible || 0
            };
          } catch (error) {
            // If product not found, use what we have
            return {
              ...detalle,
              stock_disponible: 0
            };
          }
        })
      );

      recalculateTotals();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar la venta',
        duration: 5000
      });
      goBack();
    } finally {
      loading = false;
    }
  }

  // Cliente search
  async function searchClientes(search: string) {
    if (search.length < 2) {
      clienteResults = [];
      showClienteResults = false;
      return;
    }

    try {
      clienteResults = await ventasAPI.searchClientes(search);
      showClienteResults = true;
    } catch (error) {
      console.error('Error searching clientes:', error);
      clienteResults = [];
    }
  }

  function handleClienteSearch() {
    if (!canEdit) return;

    clearTimeout(clienteSearchTimer);
    clienteSearchTimer = setTimeout(() => {
      searchClientes(clienteSearch);
    }, 300);
  }

  function selectCliente(cliente: Cliente) {
    if (!canEdit) return;

    clienteId = cliente.id;
    clienteNombre = `${cliente.nombre} (${cliente.identificacion})`;
    clienteSearch = clienteNombre;
    showClienteResults = false;
    clearError('cliente');
  }

  function clearCliente() {
    if (!canEdit) return;

    clienteId = null;
    clienteNombre = '';
    clienteSearch = '';
    showClienteResults = false;
  }

  // Producto search
  async function searchProductos(search: string) {
    if (search.length < 2) {
      productoResults = [];
      showProductoResults = false;
      return;
    }

    try {
      productoResults = await ventasAPI.searchProductos(search);
      showProductoResults = true;
    } catch (error) {
      console.error('Error searching productos:', error);
      productoResults = [];
    }
  }

  function handleProductoSearch() {
    if (!canEdit) return;

    clearTimeout(productoSearchTimer);
    productoSearchTimer = setTimeout(() => {
      searchProductos(productoSearch);
    }, 300);
  }

  function addProducto(producto: Producto) {
    if (!canEdit) return;

    // Check if product already exists in details
    const existingIndex = detalles.findIndex(d => d.producto_id === producto.id);

    if (existingIndex >= 0) {
      // Increase quantity if enough stock
      const existing = detalles[existingIndex];
      if (existing.cantidad + 1 <= producto.stock_disponible) {
        detalles[existingIndex].cantidad += 1;
        calculateDetalleValues(existingIndex);
      } else {
        notifications.add({
          type: 'warning',
          title: 'Stock insuficiente',
          message: `No hay suficiente stock disponible para ${producto.nombre}`,
          duration: 3000
        });
      }
    } else {
      // Add new product
      const newDetalle = {
        producto_id: producto.id,
        descripcion_producto: producto.nombre,
        cantidad: 1,
        precio_unitario: producto.precio,
        porcentaje_descuento: 0,
        stock_disponible: producto.stock_disponible
      };
      detalles = [...detalles, newDetalle];
      calculateDetalleValues(detalles.length - 1);
    }

    productoSearch = '';
    showProductoResults = false;
    recalculateTotals();
  }

  function removeDetalle(index: number) {
    if (!canEdit) return;

    detalles = detalles.filter((_, i) => i !== index);
    recalculateTotals();
  }

  function calculateDetalleValues(index: number) {
    const detalle = detalles[index];
    const subtotalBeforeDiscount = detalle.cantidad * detalle.precio_unitario;
    const valorDescuento = (subtotalBeforeDiscount * detalle.porcentaje_descuento) / 100;
    const subtotalAntesImpuesto = subtotalBeforeDiscount - valorDescuento;
    const valorImpuesto = (subtotalAntesImpuesto * porcentajeImpuesto) / 100;
    const subtotalItem = subtotalAntesImpuesto + valorImpuesto;

    detalles[index] = {
      ...detalle,
      valor_descuento: valorDescuento,
      subtotal_antes_impuesto: subtotalAntesImpuesto,
      valor_impuesto: valorImpuesto,
      subtotal_item: subtotalItem
    };
  }

  function recalculateTotals() {
    // Recalculate all details first
    detalles.forEach((_, index) => {
      calculateDetalleValues(index);
    });

    // Calculate totals
    subtotal = detalles.reduce((sum, d) => sum + (d.cantidad * d.precio_unitario), 0);
    totalDescuento = detalles.reduce((sum, d) => sum + (d.valor_descuento || 0), 0);
    totalImpuesto = detalles.reduce((sum, d) => sum + (d.valor_impuesto || 0), 0);
    total = detalles.reduce((sum, d) => sum + (d.subtotal_item || 0), 0);

    // Trigger reactivity
    detalles = [...detalles];
  }

  function handleCantidadChange(index: number, event: Event) {
    if (!canEdit) return;

    const input = event.target as HTMLInputElement;
    const newCantidad = parseInt(input.value) || 1;
    const detalle = detalles[index];

    if (newCantidad > detalle.stock_disponible) {
      notifications.add({
        type: 'warning',
        title: 'Stock insuficiente',
        message: `Solo hay ${detalle.stock_disponible} unidades disponibles`,
        duration: 3000
      });
      input.value = detalle.stock_disponible.toString();
      detalles[index].cantidad = detalle.stock_disponible;
    } else if (newCantidad < 1) {
      input.value = '1';
      detalles[index].cantidad = 1;
    } else {
      detalles[index].cantidad = newCantidad;
    }

    calculateDetalleValues(index);
    recalculateTotals();
  }

  function handlePrecioChange(index: number, event: Event) {
    if (!canEdit) return;

    const input = event.target as HTMLInputElement;
    const newPrecio = parseFloat(input.value) || 0;
    detalles[index].precio_unitario = newPrecio;
    calculateDetalleValues(index);
    recalculateTotals();
  }

  function handleDescuentoChange(index: number, event: Event) {
    if (!canEdit) return;

    const input = event.target as HTMLInputElement;
    const newDescuento = parseFloat(input.value) || 0;
    if (newDescuento > 100) {
      input.value = '100';
      detalles[index].porcentaje_descuento = 100;
    } else if (newDescuento < 0) {
      input.value = '0';
      detalles[index].porcentaje_descuento = 0;
    } else {
      detalles[index].porcentaje_descuento = newDescuento;
    }
    calculateDetalleValues(index);
    recalculateTotals();
  }

  function handleImpuestoChange() {
    if (!canEdit) return;

    if (porcentajeImpuesto > 100) {
      porcentajeImpuesto = 100;
    } else if (porcentajeImpuesto < 0) {
      porcentajeImpuesto = 0;
    }
    recalculateTotals();
  }

  // Validation
  function validateForm(): boolean {
    errors = {};

    if (!clienteId) {
      errors.cliente = 'Debe seleccionar un cliente';
    }

    if (detalles.length === 0) {
      errors.detalles = 'Debe agregar al menos un producto';
    }

    if (total <= 0) {
      errors.total = 'El total debe ser mayor a 0';
    }

    return Object.keys(errors).length === 0;
  }

  function clearError(field: string) {
    if (errors[field]) {
      delete errors[field];
      errors = { ...errors };
    }
  }

  async function saveVenta() {
    if (!validateForm()) {
      notifications.add({
        type: 'error',
        title: 'Formulario inválido',
        message: 'Por favor corrija los errores antes de continuar',
        duration: 5000
      });
      return;
    }

    if (!canEdit) {
      notifications.add({
        type: 'error',
        title: 'No editable',
        message: 'Esta venta no se puede editar',
        duration: 3000
      });
      return;
    }

    saving = true;
    try {
      const ventaData: VentaUpdate = {
        cliente_id: clienteId!,
        tipo_venta: tipoVenta,
        porcentaje_impuesto: porcentajeImpuesto,
        observaciones: observaciones || undefined,
        detalles: detalles.map(d => ({
          producto_id: d.producto_id,
          descripcion_producto: d.descripcion_producto,
          cantidad: d.cantidad,
          precio_unitario: d.precio_unitario,
          porcentaje_descuento: d.porcentaje_descuento
        }))
      };

      console.log('Datos enviados para actualización:', ventaData);
      const updatedVenta = await ventasAPI.updateVenta(ventaId!, ventaData);
      console.log('Respuesta de actualización:', updatedVenta);

      notifications.add({
        type: 'success',
        title: 'Venta actualizada',
        message: `La venta #${updatedVenta.numero_venta || updatedVenta.id} ha sido actualizada exitosamente. Se han actualizado todos los campos y detalles.`,
        duration: 5000
      });

      // Wait a moment to show the notification, then redirect
      setTimeout(() => {
        goBack();
      }, 2000);
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al actualizar venta',
        message: error instanceof Error ? error.message : 'Error inesperado al actualizar la venta',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  }

  function goBack() {
    window.location.href = '/panel/ventas';
  }

  function goHome() {
    window.location.href = '/panel/';
  }

  onMount(() => {
    loadVenta();
  });
</script>

<div>
  <!-- Breadcrumbs -->
  <nav class="flex mb-6" aria-label="Breadcrumb">
    <ol class="inline-flex items-center space-x-1 md:space-x-3">
      <li class="inline-flex items-center">
        <button
          on:click={goHome}
          class="inline-flex items-center text-sm font-medium text-gray-700 hover:text-primary-600"
        >
          <Home class="w-4 h-4 mr-2" />
          Inicio
        </button>
      </li>
      <li>
        <div class="flex items-center">
          <svg class="w-6 h-6 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"></path>
          </svg>
          <button
            on:click={goBack}
            class="ml-1 text-sm font-medium text-gray-700 hover:text-primary-600 md:ml-2"
          >
            Ventas
          </button>
        </div>
      </li>
      <li aria-current="page">
        <div class="flex items-center">
          <svg class="w-6 h-6 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"></path>
          </svg>
          <span class="ml-1 text-sm font-medium text-gray-500 md:ml-2">
            Editar Venta {ventaCompleta ? `#${ventaCompleta.numero_venta || ventaCompleta.id}` : ''}
          </span>
        </div>
      </li>
    </ol>
  </nav>

  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
          {loading ? 'Cargando...' : `Editar Venta #${ventaCompleta?.numero_venta || ventaCompleta?.id || ''}`}
        </h1>
        <p class="text-slate-600 text-sm">
          {canEdit
            ? 'Modifica los datos de la venta (solo disponible en estado CREADO)'
            : 'Esta venta no se puede editar porque no está en estado CREADO'
          }
        </p>
      </div>
      <div class="flex gap-3">
        <button
          on:click={goBack}
          class="inline-flex items-center gap-2 px-4 py-2.5 border border-gray-300 text-gray-700 text-sm font-medium rounded-xl hover:bg-gray-50 transition-all duration-200"
        >
          <ArrowLeft class="h-4 w-4" />
          Volver
        </button>
        {#if canEdit}
          <button
            on:click={saveVenta}
            disabled={saving || loading}
            class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
          >
            {#if saving}
              <LoadingSpinner size="small" />
            {:else}
              <Save class="h-4 w-4" />
            {/if}
            {saving ? 'Guardando...' : 'Actualizar Venta'}
          </button>
        {/if}
      </div>
    </div>
  </div>

  {#if loading}
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <LoadingSpinner message="Cargando datos de la venta..." />
    </div>
  {:else if !canEdit}
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
      <div class="flex flex-col items-center justify-center py-16">
        <div class="h-16 w-16 rounded-full bg-gradient-to-br from-orange-500 to-orange-600 flex items-center justify-center mb-4 ring-2 ring-white shadow-sm">
          <Lock class="h-8 w-8 text-white" />
        </div>
        <h3 class="text-lg font-semibold text-slate-900 mb-2">Venta no editable</h3>
        <p class="text-sm text-slate-500 text-center max-w-md mb-4">
          Esta venta está en estado <strong>{ventaCompleta?.estado}</strong> y no se puede editar.
          Solo las ventas en estado CREADO pueden ser modificadas.
        </p>
        <button
          on:click={goBack}
          class="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          Volver a ventas
        </button>
      </div>
    </div>
  {:else}
    <div class="space-y-6">
      <!-- Encabezado de Venta -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <h3 class="text-lg font-medium text-gray-900 mb-4 flex items-center">
          <User class="h-5 w-5 text-gray-400 mr-2" />
          Información de la Venta
        </h3>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <!-- Cliente Search -->
          <div class="relative">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Cliente *
              {#if errors.cliente}
                <span class="text-red-600 text-xs ml-1">{errors.cliente}</span>
              {/if}
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search class="h-4 w-4 text-gray-400" />
              </div>
              <input
                bind:value={clienteSearch}
                on:input={handleClienteSearch}
                on:focus={() => clienteSearch && searchClientes(clienteSearch)}
                type="text"
                placeholder="Buscar cliente..."
                disabled={!canEdit}
                class="block w-full pl-10 pr-10 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 {errors.cliente ? 'border-red-300 focus:border-red-500 focus:ring-red-500/20' : ''} {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
              />
              {#if clienteId && canEdit}
                <button
                  on:click={clearCliente}
                  class="absolute inset-y-0 right-0 pr-3 flex items-center"
                >
                  <svg class="h-4 w-4 text-gray-400 hover:text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              {/if}
            </div>

            <!-- Cliente Results -->
            {#if showClienteResults && clienteResults.length > 0 && canEdit}
              <div class="absolute z-10 mt-1 w-full bg-white shadow-lg max-h-60 rounded-md py-1 text-base ring-1 ring-black ring-opacity-5 overflow-auto focus:outline-none sm:text-sm">
                {#each clienteResults as cliente}
                  <button
                    on:click={() => selectCliente(cliente)}
                    class="w-full text-left px-4 py-2 hover:bg-gray-100 flex items-center justify-between"
                  >
                    <div>
                      <div class="font-medium text-gray-900">{cliente.nombre}</div>
                      <div class="text-sm text-gray-500">{cliente.identificacion}</div>
                    </div>
                    {#if cliente.email}
                      <div class="text-xs text-gray-400">{cliente.email}</div>
                    {/if}
                  </button>
                {/each}
              </div>
            {/if}
          </div>

          <!-- Tipo Venta -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Tipo de Venta</label>
            <select
              bind:value={tipoVenta}
              disabled={!canEdit}
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
            >
              {#each Object.entries(tipoVentaLabels) as [value, label]}
                <option value={value}>{label}</option>
              {/each}
            </select>
          </div>

          <!-- Porcentaje Impuesto -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Impuesto (%)</label>
            <input
              bind:value={porcentajeImpuesto}
              on:input={handleImpuestoChange}
              type="number"
              min="0"
              max="100"
              step="0.01"
              disabled={!canEdit}
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
            />
          </div>

          <!-- Observaciones -->
          <div class="md:col-span-2 lg:col-span-3">
            <label class="block text-sm font-medium text-gray-700 mb-2">Observaciones</label>
            <textarea
              bind:value={observaciones}
              rows="3"
              placeholder="Comentarios adicionales sobre la venta..."
              disabled={!canEdit}
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
            ></textarea>
          </div>
        </div>
      </div>

      <!-- Productos -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-medium text-gray-900 flex items-center">
            <Package class="h-5 w-5 text-gray-400 mr-2" />
            Productos ({detalles.length})
          </h3>
          {#if errors.detalles}
            <span class="text-red-600 text-sm">{errors.detalles}</span>
          {/if}
        </div>

        <!-- Producto Search -->
        {#if canEdit}
          <div class="relative mb-6">
            <label class="block text-sm font-medium text-gray-700 mb-2">Agregar Producto</label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search class="h-4 w-4 text-gray-400" />
              </div>
              <input
                bind:value={productoSearch}
                on:input={handleProductoSearch}
                on:focus={() => productoSearch && searchProductos(productoSearch)}
                type="text"
                placeholder="Buscar producto por nombre o código..."
                class="block w-full pl-10 pr-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200"
              />
            </div>

            <!-- Producto Results -->
            {#if showProductoResults && productoResults.length > 0}
              <div class="absolute z-10 mt-1 w-full bg-white shadow-lg max-h-60 rounded-md py-1 text-base ring-1 ring-black ring-opacity-5 overflow-auto focus:outline-none sm:text-sm">
                {#each productoResults as producto}
                  <button
                    on:click={() => addProducto(producto)}
                    class="w-full text-left px-4 py-2 hover:bg-gray-100 flex items-center justify-between"
                    disabled={producto.stock_disponible <= 0}
                  >
                    <div class="flex-1">
                      <div class="font-medium text-gray-900">{producto.nombre}</div>
                      <div class="text-sm text-gray-500 flex items-center justify-between">
                        <span>{producto.codigo}</span>
                        <span class="text-right">
                          Stock: {producto.stock_disponible} • {formatCurrency(producto.precio)}
                        </span>
                      </div>
                    </div>
                  </button>
                {/each}
              </div>
            {/if}
          </div>
        {/if}

        <!-- Detalles Table -->
        {#if detalles.length > 0}
          <div class="overflow-x-auto">
            <table class="min-w-full divide-y divide-gray-200">
              <thead class="bg-gray-50">
                <tr>
                  <th class="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Producto
                  </th>
                  <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Cantidad
                  </th>
                  <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Precio Unit.
                  </th>
                  <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Desc. %
                  </th>
                  <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Subtotal
                  </th>
                  {#if canEdit}
                    <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Acciones
                    </th>
                  {/if}
                </tr>
              </thead>
              <tbody class="bg-white divide-y divide-gray-200">
                {#each detalles as detalle, index}
                  <tr>
                    <td class="px-4 py-3">
                      <div>
                        <p class="text-sm font-medium text-gray-900">{detalle.descripcion_producto}</p>
                        <p class="text-xs text-gray-500">ID: {detalle.producto_id} • Stock: {detalle.stock_disponible}</p>
                      </div>
                    </td>
                    <td class="px-4 py-3 text-center">
                      <input
                        type="number"
                        min="1"
                        max={detalle.stock_disponible}
                        value={detalle.cantidad}
                        on:input={(e) => handleCantidadChange(index, e)}
                        disabled={!canEdit}
                        class="w-20 px-2 py-1 text-center border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
                      />
                    </td>
                    <td class="px-4 py-3 text-right">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        value={detalle.precio_unitario}
                        on:input={(e) => handlePrecioChange(index, e)}
                        disabled={!canEdit}
                        class="w-24 px-2 py-1 text-right border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
                      />
                    </td>
                    <td class="px-4 py-3 text-center">
                      <input
                        type="number"
                        min="0"
                        max="100"
                        step="0.01"
                        value={detalle.porcentaje_descuento}
                        on:input={(e) => handleDescuentoChange(index, e)}
                        disabled={!canEdit}
                        class="w-20 px-2 py-1 text-center border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 {!canEdit ? 'bg-gray-50 cursor-not-allowed' : ''}"
                      />
                    </td>
                    <td class="px-4 py-3 text-right text-sm font-medium text-gray-900">
                      {formatCurrency(detalle.subtotal_item || 0)}
                    </td>
                    {#if canEdit}
                      <td class="px-4 py-3 text-center">
                        <button
                          on:click={() => removeDetalle(index)}
                          class="p-1 text-red-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                          title="Eliminar producto"
                        >
                          <Trash2 class="h-4 w-4" />
                        </button>
                      </td>
                    {/if}
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        {:else}
          <div class="bg-gray-50 rounded-lg p-6 text-center">
            <Package class="h-12 w-12 text-gray-400 mx-auto mb-2" />
            <p class="text-sm text-gray-500">No hay productos en esta venta</p>
          </div>
        {/if}
      </div>

      <!-- Totales -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <h3 class="text-lg font-medium text-gray-900 mb-4 flex items-center">
          <Calculator class="h-5 w-5 text-gray-400 mr-2" />
          Resumen de Totales
        </h3>

        <div class="space-y-3">
          <div class="flex justify-between text-sm">
            <span class="text-gray-600">Subtotal:</span>
            <span class="font-medium text-gray-900">{formatCurrency(subtotal)}</span>
          </div>
          {#if totalDescuento > 0}
            <div class="flex justify-between text-sm">
              <span class="text-gray-600">Descuentos:</span>
              <span class="font-medium text-red-600">-{formatCurrency(totalDescuento)}</span>
            </div>
          {/if}
          <div class="flex justify-between text-sm">
            <span class="text-gray-600">Impuestos ({porcentajeImpuesto}%):</span>
            <span class="font-medium text-gray-900">{formatCurrency(totalImpuesto)}</span>
          </div>
          <div class="border-t border-gray-200 pt-3">
            <div class="flex justify-between text-lg font-semibold">
              <span class="text-gray-900">Total:</span>
              <span class="text-gray-900 {errors.total ? 'text-red-600' : ''}">{formatCurrency(total)}</span>
            </div>
            {#if errors.total}
              <p class="text-red-600 text-xs mt-1 text-right">{errors.total}</p>
            {/if}
          </div>
        </div>
      </div>
    </div>
  {/if}
</div>