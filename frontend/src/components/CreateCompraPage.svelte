<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ArrowLeft,
    Save,
    Plus,
    Search,
    Trash2,
    User,
    Package,
    Calculator,
    AlertTriangle,
    ShoppingBag,
    Home
  } from 'lucide-svelte';
  import { comprasAPI, type CompraCreateWithDetalles, type Proveedor, type Producto } from '../lib/api/compras';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import { canCreateVentas, userCaja } from '../lib/stores/caja';
  import LoadingSpinner from './LoadingSpinner.svelte';

  // Form data
  let proveedorId: number | null = null;
  let proveedorNombre = '';
  let tipoCompra: 'CONTADO' | 'CREDITO' | 'TRANSFERENCIA' = 'CONTADO';
  let porcentajeImpuesto = 12.00;
  let observaciones = '';
  let detalles: any[] = [];

  // Search states
  let proveedorSearch = '';
  let proveedorResults: Proveedor[] = [];
  let showProveedorResults = false;
  let proveedorSearchTimer: NodeJS.Timeout;

  let productoSearch = '';
  let productoResults: Producto[] = [];
  let showProductoResults = false;
  let productoSearchTimer: NodeJS.Timeout;

  // Form validation and state
  let loading = false;
  let saving = false;
  let errors: { [key: string]: string } = {};

  // Calculations
  let subtotal = 0;
  let totalDescuento = 0;
  let totalImpuesto = 0;
  let total = 0;

  const tipoCompraLabels = {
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

  // Proveedor search
  async function searchProveedores(search: string) {
    if (search.length < 2) {
      proveedorResults = [];
      showProveedorResults = false;
      return;
    }

    try {
      proveedorResults = await comprasAPI.searchProveedores(search);
      showProveedorResults = true;
    } catch (error) {
      console.error('Error searching proveedores:', error);
      proveedorResults = [];
      showProveedorResults = false;
    }
  }

  function handleProveedorSearch() {
    clearTimeout(proveedorSearchTimer);
    proveedorSearchTimer = setTimeout(() => {
      searchProveedores(proveedorSearch);
    }, 300);
  }

  function selectProveedor(proveedor: Proveedor) {
    proveedorId = proveedor.id;
    proveedorNombre = `${proveedor.nombre} (${proveedor.identificacion})`;
    proveedorSearch = proveedorNombre;
    showProveedorResults = false;
    clearError('proveedor');
  }

  function clearProveedor() {
    proveedorId = null;
    proveedorNombre = '';
    proveedorSearch = '';
    showProveedorResults = false;
  }

  // Producto search
  async function searchProductos(search: string) {
    if (search.length < 2) {
      productoResults = [];
      showProductoResults = false;
      return;
    }

    try {
      productoResults = await comprasAPI.searchProductos(search);
      showProductoResults = true;
    } catch (error) {
      console.error('Error searching productos:', error);
      productoResults = [];
      showProductoResults = false;
    }
  }

  function handleProductoSearch() {
    clearTimeout(productoSearchTimer);
    productoSearchTimer = setTimeout(() => {
      searchProductos(productoSearch);
    }, 300);
  }

  function addProducto(producto: Producto) {
    // Check if product already exists in details
    const existingIndex = detalles.findIndex(d => d.producto_id === producto.id);

    if (existingIndex >= 0) {
      // Increase quantity
      detalles[existingIndex].cantidad += 1;
      calculateDetalleValues(existingIndex);
    } else {
      // Add new product
      const newDetalle = {
        producto_id: producto.id,
        descripcion_producto: producto.nombre,
        cantidad: 1,
        costo_unitario: producto.precio,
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
    detalles = detalles.filter((_, i) => i !== index);
    recalculateTotals();
  }

  function calculateDetalleValues(index: number) {
    const detalle = detalles[index];
    const subtotalBeforeDiscount = detalle.cantidad * detalle.costo_unitario;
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
    subtotal = detalles.reduce((sum, d) => sum + (d.cantidad * d.costo_unitario), 0);
    totalDescuento = detalles.reduce((sum, d) => sum + (d.valor_descuento || 0), 0);
    totalImpuesto = detalles.reduce((sum, d) => sum + (d.valor_impuesto || 0), 0);
    total = detalles.reduce((sum, d) => sum + (d.subtotal_item || 0), 0);

    // Trigger reactivity
    detalles = [...detalles];
  }

  function handleCantidadChange(index: number, event: Event) {
    const input = event.target as HTMLInputElement;
    const newCantidad = parseInt(input.value) || 1;

    if (newCantidad < 1) {
      input.value = '1';
      detalles[index].cantidad = 1;
    } else {
      detalles[index].cantidad = newCantidad;
    }

    calculateDetalleValues(index);
    recalculateTotals();
  }

  function handleCostoChange(index: number, event: Event) {
    const input = event.target as HTMLInputElement;
    const newCosto = parseFloat(input.value) || 0;
    detalles[index].costo_unitario = newCosto;
    calculateDetalleValues(index);
    recalculateTotals();
  }

  function handleDescuentoChange(index: number, event: Event) {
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

    if (!proveedorId) {
      errors.proveedor = 'Debe seleccionar un proveedor';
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

  async function saveCompra() {
    if (!validateForm()) {
      notifications.add({
        type: 'error',
        title: 'Formulario inválido',
        message: 'Por favor corrija los errores antes de continuar',
        duration: 5000
      });
      return;
    }

    if (!$canCreateVentas) {
      notifications.add({
        type: 'error',
        title: 'Sin permisos',
        message: 'No tienes una caja asignada para crear compras',
        duration: 3000
      });
      return;
    }

    saving = true;
    try {
      // Get user and caja information
      if (!$currentUser) {
        throw new Error('Usuario no autenticado');
      }

      if (!$userCaja) {
        throw new Error('No tienes una caja asignada');
      }

      const compraData: CompraCreateWithDetalles = {
        proveedor_id: proveedorId!,
        comprador_id: $currentUser.id,
        sucursal_id: $userCaja.sucursal_id,
        caja_id: $userCaja.id,
        tipo_compra: tipoCompra,
        porcentaje_impuesto: porcentajeImpuesto,
        observaciones: observaciones || undefined,
        detalles: detalles.map(d => ({
          producto_id: d.producto_id,
          descripcion_producto: d.descripcion_producto,
          cantidad: d.cantidad,
          costo_unitario: d.costo_unitario,
          porcentaje_descuento: d.porcentaje_descuento
        }))
      };

      const nuevaCompra = await comprasAPI.createCompraWithDetalles(compraData);

      notifications.add({
        type: 'success',
        title: 'Compra creada',
        message: `La compra #${nuevaCompra.numero_compra || nuevaCompra.id} ha sido creada exitosamente`,
        duration: 3000
      });

      // Redirect to compra detail or list
      window.location.href = '/panel/compras';
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error al crear compra',
        message: error instanceof Error ? error.message : 'Error inesperado al crear la compra',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  }

  function goBack() {
    window.location.href = '/panel/compras';
  }

  function goHome() {
    window.location.href = '/panel/';
  }

  onMount(() => {
    // La información de la caja se carga automáticamente por el store global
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
            Compras
          </button>
        </div>
      </li>
      <li aria-current="page">
        <div class="flex items-center">
          <svg class="w-6 h-6 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"></path>
          </svg>
          <span class="ml-1 text-sm font-medium text-gray-500 md:ml-2">Nueva Compra</span>
        </div>
      </li>
    </ol>
  </nav>

  <!-- Header -->
  <div class="mb-6">
    <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div class="space-y-1">
        <h1 class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent">
          Nueva Compra
        </h1>
        <p class="text-slate-600 text-sm">Crea una nueva compra ingresando los datos del proveedor y productos</p>
      </div>
      <div class="flex gap-3">
        <button
          on:click={goBack}
          class="inline-flex items-center gap-2 px-4 py-2.5 border border-gray-300 text-gray-700 text-sm font-medium rounded-xl hover:bg-gray-50 transition-all duration-200"
        >
          <ArrowLeft class="h-4 w-4" />
          Volver
        </button>
        <button
          on:click={saveCompra}
          disabled={saving || !$canCreateVentas}
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl transform hover:-translate-y-0.5 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
        >
          {#if saving}
            <LoadingSpinner size="small" />
          {:else}
            <Save class="h-4 w-4" />
          {/if}
          {saving ? 'Guardando...' : 'Guardar Compra'}
        </button>
      </div>
    </div>
  </div>

  {#if !$canCreateVentas}
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm mb-6">
      <div class="flex flex-col items-center justify-center py-16">
        <div class="h-16 w-16 rounded-full bg-gradient-to-br from-red-500 to-red-600 flex items-center justify-center mb-4 ring-2 ring-white shadow-sm">
          <AlertTriangle class="h-8 w-8 text-white" />
        </div>
        <h3 class="text-lg font-semibold text-slate-900 mb-2">No se puede crear compra</h3>
        <p class="text-sm text-slate-500 text-center max-w-md mb-4">
          No tienes una caja asignada. Para crear compras necesitas tener una caja activa asignada.
        </p>
        <button
          on:click={goBack}
          class="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          Volver a compras
        </button>
      </div>
    </div>
  {:else}
    <div class="space-y-6">
      <!-- Encabezado de Compra -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <h3 class="text-lg font-medium text-gray-900 mb-4 flex items-center">
          <User class="h-5 w-5 text-gray-400 mr-2" />
          Información de la Compra
        </h3>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <!-- Proveedor Search -->
          <div class="relative">
            <label class="block text-sm font-medium text-gray-700 mb-2">
              Proveedor *
              {#if errors.proveedor}
                <span class="text-red-600 text-xs ml-1">{errors.proveedor}</span>
              {/if}
            </label>
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search class="h-4 w-4 text-gray-400" />
              </div>
              <input
                bind:value={proveedorSearch}
                on:input={handleProveedorSearch}
                on:focus={() => proveedorSearch && searchProveedores(proveedorSearch)}
                type="text"
                placeholder="Buscar proveedor..."
                class="block w-full pl-10 pr-10 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 {errors.proveedor ? 'border-red-300 focus:border-red-500 focus:ring-red-500/20' : ''}"
              />
              {#if proveedorId}
                <button
                  on:click={clearProveedor}
                  class="absolute inset-y-0 right-0 pr-3 flex items-center"
                >
                  <svg class="h-4 w-4 text-gray-400 hover:text-gray-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              {/if}
            </div>

            <!-- Proveedor Results -->
            {#if showProveedorResults && proveedorResults.length > 0}
              <div class="absolute z-10 mt-1 w-full bg-white shadow-lg max-h-60 rounded-md py-1 text-base ring-1 ring-black ring-opacity-5 overflow-auto focus:outline-none sm:text-sm">
                {#each proveedorResults as proveedor}
                  <button
                    on:click={() => selectProveedor(proveedor)}
                    class="w-full text-left px-4 py-2 hover:bg-gray-100 flex items-center justify-between"
                  >
                    <div>
                      <div class="font-medium text-gray-900">{proveedor.nombre}</div>
                      <div class="text-sm text-gray-500">{proveedor.identificacion}</div>
                    </div>
                    {#if proveedor.email}
                      <div class="text-xs text-gray-400">{proveedor.email}</div>
                    {/if}
                  </button>
                {/each}
              </div>
            {/if}
          </div>

          <!-- Tipo Compra -->
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">Tipo de Compra</label>
            <select
              bind:value={tipoCompra}
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200"
            >
              {#each Object.entries(tipoCompraLabels) as [value, label]}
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
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200"
            />
          </div>

          <!-- Observaciones -->
          <div class="md:col-span-2 lg:col-span-3">
            <label class="block text-sm font-medium text-gray-700 mb-2">Observaciones</label>
            <textarea
              bind:value={observaciones}
              rows="3"
              placeholder="Comentarios adicionales sobre la compra..."
              class="block w-full px-3 py-2.5 border border-gray-300 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200"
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
                    Costo Unit.
                  </th>
                  <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Desc. %
                  </th>
                  <th class="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Subtotal
                  </th>
                  <th class="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Acciones
                  </th>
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
                        value={detalle.cantidad}
                        on:input={(e) => handleCantidadChange(index, e)}
                        class="w-20 px-2 py-1 text-center border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                      />
                    </td>
                    <td class="px-4 py-3 text-right">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        value={detalle.costo_unitario}
                        on:input={(e) => handleCostoChange(index, e)}
                        class="w-24 px-2 py-1 text-right border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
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
                        class="w-20 px-2 py-1 text-center border border-gray-300 rounded text-sm focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500"
                      />
                    </td>
                    <td class="px-4 py-3 text-right text-sm font-medium text-gray-900">
                      {formatCurrency(detalle.subtotal_item || 0)}
                    </td>
                    <td class="px-4 py-3 text-center">
                      <button
                        on:click={() => removeDetalle(index)}
                        class="p-1 text-red-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                        title="Eliminar producto"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                {/each}
              </tbody>
            </table>
          </div>
        {:else}
          <div class="bg-gray-50 rounded-lg p-6 text-center">
            <Package class="h-12 w-12 text-gray-400 mx-auto mb-2" />
            <p class="text-sm text-gray-500">No hay productos agregados</p>
            <p class="text-xs text-gray-400 mt-1">Busca y selecciona productos para agregarlos a la compra</p>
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
