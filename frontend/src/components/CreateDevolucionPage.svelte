<script lang="ts">
  import { onMount } from 'svelte';
  import {
    ArrowLeft,
    Save,
    Search,
    Trash2,
    ShoppingCart,
    Package,
    AlertTriangle,
    Plus,
    Minus,
    X
  } from 'lucide-svelte';
  import {
    devolucionesAPI,
    type DevolucionCreate,
    type MotivoDevolucion,
    type MetodoReembolso,
    type EstadoProductoDevuelto
  } from '../lib/api/devoluciones';
  import { notifications } from '../lib/stores/notifications';
  import { currentUser } from '../lib/stores/auth';
  import LoadingSpinner from './LoadingSpinner.svelte';

  // Venta selection
  let ventaSearch = '';
  let ventaResults: any[] = [];
  let showVentaResults = false;
  let ventaSearchTimer: NodeJS.Timeout;
  let selectedVenta: any = null;
  let ventaDetalles: any[] = [];

  // Form data
  let motivo: MotivoDevolucion = 'PRODUCTO_DEFECTUOSO';
  let metodoReembolso: MetodoReembolso = 'EFECTIVO';
  let descripcion = '';
  let observaciones = '';
  let detallesDevolucion: any[] = [];

  // State
  let loading = false;
  let saving = false;
  let loadingVentaDetalles = false;

  const motivoOptions = devolucionesAPI.getMotivosDevoluciones();
  const metodoReembolsoOptions = devolucionesAPI.getMetodosReembolso();
  const estadoProductoOptions = devolucionesAPI.getEstadosProducto();

  const formatCurrency = (amount: number) => {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(amount);
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleDateString('es-ES', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  // Search ventas
  async function searchVentas(search: string) {
    if (search.length < 2) {
      ventaResults = [];
      showVentaResults = false;
      return;
    }

    console.log('🔍 Buscando ventas con término:', search);
    try {
      ventaResults = await devolucionesAPI.searchVentas(search);
      console.log('✅ Ventas encontradas:', ventaResults.length, ventaResults);
      showVentaResults = true;
    } catch (error) {
      console.error('❌ Error searching ventas:', error);
      notifications.add({
        type: 'error',
        title: 'Error al buscar ventas',
        message: error instanceof Error ? error.message : 'No se pudo buscar las ventas. Verifica tus permisos.',
        duration: 5000
      });
      ventaResults = [];
      showVentaResults = false;
    }
  }

  function handleVentaSearch() {
    clearTimeout(ventaSearchTimer);
    ventaSearchTimer = setTimeout(() => {
      searchVentas(ventaSearch);
    }, 300);
  }

  async function selectVenta(venta: any) {
    selectedVenta = venta;
    ventaSearch = `${venta.numero_venta} - ${venta.cliente_nombre || 'Cliente'}`;
    showVentaResults = false;

    // Load venta details
    await loadVentaDetalles(venta.id);
  }

  async function loadVentaDetalles(ventaId: number) {
    loadingVentaDetalles = true;
    try {
      const ventaCompleta = await devolucionesAPI.getVentaDetalles(ventaId);
      ventaDetalles = ventaCompleta.detalles || [];

      // Initialize detalles devolucion with all products (user can remove what they don't want to return)
      detallesDevolucion = [];
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar detalles de la venta',
        duration: 5000
      });
      ventaDetalles = [];
    } finally {
      loadingVentaDetalles = false;
    }
  }

  function clearVenta() {
    selectedVenta = null;
    ventaSearch = '';
    ventaDetalles = [];
    detallesDevolucion = [];
    showVentaResults = false;
  }

  function addProductoDevolucion(detalleVenta: any) {
    // Check if already added
    const exists = detallesDevolucion.find(d => d.producto_id === detalleVenta.producto_id);
    if (exists) {
      notifications.add({
        type: 'warning',
        title: 'Producto ya agregado',
        message: 'Este producto ya está en la lista de devolución',
        duration: 3000
      });
      return;
    }

    detallesDevolucion = [
      ...detallesDevolucion,
      {
        venta_detalle_id: detalleVenta.id,
        producto_id: detalleVenta.producto_id,
        descripcion_producto: detalleVenta.descripcion_producto,
        cantidad: 1,
        cantidad_maxima: detalleVenta.cantidad,
        precio_unitario: detalleVenta.precio_unitario,
        estado_producto: 'BUENO' as EstadoProductoDevuelto,
        observaciones: '',
        monto_reembolso_ajustado: detalleVenta.precio_unitario // Cantidad inicial (1) * precio
      }
    ];
  }

  function removeProductoDevolucion(index: number) {
    detallesDevolucion = detallesDevolucion.filter((_, i) => i !== index);
  }

  function updateCantidad(index: number, delta: number) {
    const detalle = detallesDevolucion[index];
    const newCantidad = detalle.cantidad + delta;

    if (newCantidad < 1) {
      notifications.add({
        type: 'warning',
        title: 'Cantidad mínima',
        message: 'La cantidad mínima es 1',
        duration: 3000
      });
      return;
    }

    if (newCantidad > detalle.cantidad_maxima) {
      notifications.add({
        type: 'warning',
        title: 'Cantidad máxima excedida',
        message: `La cantidad máxima a devolver es ${detalle.cantidad_maxima}`,
        duration: 3000
      });
      return;
    }

    // Actualizar cantidad
    detallesDevolucion[index].cantidad = newCantidad;

    // Actualizar monto de reembolso proporcionalmente
    detallesDevolucion[index].monto_reembolso_ajustado = newCantidad * detalle.precio_unitario;

    detallesDevolucion = [...detallesDevolucion]; // Trigger reactivity
  }

  // Calcular total reactivamente - se recalcula cuando cambia detallesDevolucion o sus valores internos
  $: totalDevolucion = detallesDevolucion.reduce((sum, d) => {
    // Usar monto_reembolso_ajustado si está definido, sino calcular automáticamente
    const montoReembolso = d.monto_reembolso_ajustado ?? (d.cantidad * d.precio_unitario);
    return sum + montoReembolso;
  }, 0);

  function validateForm(): boolean {
    if (!selectedVenta) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Debe seleccionar una venta',
        duration: 3000
      });
      return false;
    }

    if (detallesDevolucion.length === 0) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Debe agregar al menos un producto a devolver',
        duration: 3000
      });
      return false;
    }

    if (!motivo) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Debe seleccionar un motivo de devolución',
        duration: 3000
      });
      return false;
    }

    if (!metodoReembolso) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Debe seleccionar un método de reembolso',
        duration: 3000
      });
      return false;
    }

    return true;
  }

  async function handleSubmit() {
    if (!validateForm()) return;

    if (!$currentUser?.id) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo obtener el usuario actual',
        duration: 3000
      });
      return;
    }

    saving = true;
    try {
      const devolucionData: DevolucionCreate = {
        venta_id: selectedVenta!.id,
        cliente_id: selectedVenta!.cliente_id,
        usuario_registra_id: $currentUser.id,
        sucursal_id: $currentUser?.sucursal_id || 1,
        motivo_devolucion: motivo,
        metodo_reembolso: metodoReembolso,
        descripcion_motivo: descripcion || undefined,
        observaciones: observaciones || undefined,
        detalles: detallesDevolucion.map(d => ({
          venta_detalle_id: d.venta_detalle_id,
          producto_id: d.producto_id,
          descripcion_producto: d.descripcion_producto,
          cantidad: d.cantidad,
          precio_unitario: d.precio_unitario,
          estado_producto: d.estado_producto,
          observaciones: d.observaciones || undefined,
          monto_reembolso_ajustado: d.monto_reembolso_ajustado
        }))
      };

      console.log('Submitting devolucion data:', devolucionData);

      await devolucionesAPI.createDevolucion(devolucionData);

      notifications.add({
        type: 'success',
        title: 'Devolución creada',
        message: 'La devolución ha sido creada exitosamente',
        duration: 3000
      });

      // Redirect to devoluciones list
      window.location.href = '/panel/devoluciones';
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al crear la devolución',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  }

  function handleCancel() {
    window.location.href = '/panel/devoluciones';
  }
</script>

<div>
  <!-- Header -->
  <div class="mb-6">
    <div class="flex items-center gap-3">
      <a
        href="/panel/devoluciones"
        class="p-2 text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
      >
        <ArrowLeft class="h-5 w-5" />
      </a>
      <div>
        <h1
          class="text-2xl font-bold bg-gradient-to-r from-slate-900 to-slate-700 bg-clip-text text-transparent"
        >
          Nueva Devolución
        </h1>
        <p class="text-slate-600 text-sm">Registra una nueva devolución de productos</p>
      </div>
    </div>
  </div>

  <!-- Main Form -->
  <div class="space-y-6">
    <!-- Step 1: Select Venta -->
    <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
      <div class="flex items-center gap-2 mb-4">
        <div
          class="flex items-center justify-center w-8 h-8 rounded-full bg-primary-100 text-primary-700 font-semibold text-sm"
        >
          1
        </div>
        <h2 class="text-lg font-semibold text-slate-900">Seleccionar Venta</h2>
      </div>

      <div class="space-y-4">
        <!-- Venta Search -->
        <div>
          <label class="block text-sm font-medium text-slate-700 mb-2"
            >Buscar venta por número o cliente <span class="text-red-500">*</span></label
          >
          <div class="relative">
            <div
              class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none"
            >
              <Search class="h-4 w-4 text-slate-400" />
            </div>
            <input
              bind:value={ventaSearch}
              on:input={handleVentaSearch}
              on:focus={() => ventaSearch.length >= 2 && (showVentaResults = true)}
              type="text"
              placeholder="VEN-202501-0000001 o nombre del cliente..."
              disabled={selectedVenta !== null}
              class="block w-full pl-10 pr-10 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white disabled:bg-slate-50 disabled:text-slate-500"
            />
            {#if selectedVenta}
              <button
                on:click={clearVenta}
                class="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-400 hover:text-slate-600"
              >
                <X class="h-4 w-4" />
              </button>
            {/if}

            <!-- Search Results Dropdown -->
            {#if showVentaResults && ventaResults.length > 0}
              <div
                class="absolute z-10 mt-1 w-full bg-white border border-slate-200 rounded-xl shadow-lg max-h-60 overflow-auto"
              >
                {#each ventaResults as venta}
                  <button
                    on:click={() => selectVenta(venta)}
                    class="w-full px-4 py-3 hover:bg-slate-50 text-left border-b border-slate-100 last:border-b-0 transition-colors"
                  >
                    <div class="flex items-center justify-between">
                      <div>
                        <div class="text-sm font-medium text-slate-900">
                          {venta.numero_venta}
                        </div>
                        <div class="text-xs text-slate-600">
                          {venta.cliente_nombre || 'Cliente'} • {formatDate(
                            venta.fecha_venta
                          )}
                        </div>
                      </div>
                      <div class="text-sm font-semibold text-slate-900">
                        {formatCurrency(venta.total)}
                      </div>
                    </div>
                  </button>
                {/each}
              </div>
            {/if}
          </div>
        </div>

        <!-- Selected Venta Info -->
        {#if selectedVenta}
          <div class="bg-green-50 border border-green-200 rounded-lg p-4">
            <div class="flex items-start gap-3">
              <ShoppingCart class="h-5 w-5 text-green-600 flex-shrink-0 mt-0.5" />
              <div class="flex-1">
                <div class="font-medium text-green-900">
                  {selectedVenta.numero_venta}
                </div>
                <div class="text-sm text-green-700 mt-1">
                  Cliente: {selectedVenta.cliente_nombre || 'N/A'} • Fecha: {formatDate(
                    selectedVenta.fecha_venta
                  )} • Total: {formatCurrency(selectedVenta.total)}
                </div>
              </div>
            </div>
          </div>
        {/if}
      </div>
    </div>

    <!-- Step 2: Select Products to Return -->
    {#if selectedVenta}
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <div class="flex items-center gap-2 mb-4">
          <div
            class="flex items-center justify-center w-8 h-8 rounded-full bg-primary-100 text-primary-700 font-semibold text-sm"
          >
            2
          </div>
          <h2 class="text-lg font-semibold text-slate-900">
            Productos a Devolver
          </h2>
        </div>

        {#if loadingVentaDetalles}
          <div class="flex justify-center items-center p-8">
            <LoadingSpinner />
          </div>
        {:else}
          <div class="space-y-4">
            <!-- Available Products from Venta -->
            {#if ventaDetalles.length > 0 && detallesDevolucion.length < ventaDetalles.length}
              <div>
                <label class="block text-sm font-medium text-slate-700 mb-2"
                  >Productos disponibles en esta venta</label
                >
                <div class="space-y-2">
                  {#each ventaDetalles as detalle}
                    {#if !detallesDevolucion.find(d => d.producto_id === detalle.producto_id)}
                      <div
                        class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-200"
                      >
                        <div class="flex-1">
                          <div class="text-sm font-medium text-slate-900">
                            {detalle.descripcion_producto}
                          </div>
                          <div class="text-xs text-slate-600 mt-1">
                            Cantidad: {detalle.cantidad} • Precio: {formatCurrency(
                              detalle.precio_unitario
                            )}
                          </div>
                        </div>
                        <button
                          on:click={() => addProductoDevolucion(detalle)}
                          class="px-3 py-1.5 text-sm font-medium text-white bg-primary-600 hover:bg-primary-700 rounded-lg transition-colors"
                        >
                          <div class="flex items-center gap-1.5">
                            <Plus class="h-4 w-4" />
                            <span>Devolver</span>
                          </div>
                        </button>
                      </div>
                    {/if}
                  {/each}
                </div>
              </div>
            {/if}

            <!-- Products to Return -->
            {#if detallesDevolucion.length > 0}
              <div>
                <label class="block text-sm font-medium text-slate-700 mb-2"
                  >Productos seleccionados para devolución <span class="text-red-500"
                    >*</span
                  ></label
                >
                <div class="space-y-3">
                  {#each detallesDevolucion as detalle, index}
                    <div class="bg-blue-50 border border-blue-200 rounded-lg p-4">
                      <div class="flex items-start justify-between mb-3">
                        <div class="flex-1">
                          <div class="font-medium text-slate-900">
                            {detalle.descripcion_producto}
                          </div>
                          <div class="text-sm text-slate-600 mt-1">
                            Precio unitario: {formatCurrency(detalle.precio_unitario)}
                          </div>
                        </div>
                        <button
                          on:click={() => removeProductoDevolucion(index)}
                          class="p-1.5 text-red-600 hover:bg-red-100 rounded-lg transition-colors"
                        >
                          <Trash2 class="h-4 w-4" />
                        </button>
                      </div>

                      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        <!-- Cantidad -->
                        <div>
                          <label class="block text-xs font-medium text-slate-700 mb-1"
                            >Cantidad</label
                          >
                          <div class="flex items-center gap-2">
                            <button
                              on:click={() => updateCantidad(index, -1)}
                              class="p-1.5 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors"
                            >
                              <Minus class="h-4 w-4" />
                            </button>
                            <input
                              type="number"
                              bind:value={detalle.cantidad}
                              on:input={() => {
                                // Actualizar monto de reembolso cuando cambia cantidad manualmente
                                detalle.monto_reembolso_ajustado = detalle.cantidad * detalle.precio_unitario;
                                detallesDevolucion = [...detallesDevolucion];
                              }}
                              min="1"
                              max={detalle.cantidad_maxima}
                              class="block w-full px-3 py-1.5 border border-slate-200 rounded-lg text-center text-sm"
                            />
                            <button
                              on:click={() => updateCantidad(index, 1)}
                              class="p-1.5 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors"
                            >
                              <Plus class="h-4 w-4" />
                            </button>
                          </div>
                          <div class="text-xs text-slate-500 mt-1">
                            Máx: {detalle.cantidad_maxima}
                          </div>
                        </div>

                        <!-- Estado del Producto -->
                        <div>
                          <label class="block text-xs font-medium text-slate-700 mb-1"
                            >Estado del Producto</label
                          >
                          <select
                            bind:value={detalle.estado_producto}
                            class="block w-full px-3 py-1.5 border border-slate-200 rounded-lg text-sm"
                          >
                            {#each estadoProductoOptions as option}
                              <option value={option.value}>{option.label}</option>
                            {/each}
                          </select>
                        </div>

                        <!-- Subtotal Calculado -->
                        <div>
                          <label class="block text-xs font-medium text-slate-700 mb-1"
                            >Subtotal</label
                          >
                          <div
                            class="block w-full px-3 py-1.5 bg-slate-100 border border-slate-200 rounded-lg text-sm font-semibold text-slate-900"
                          >
                            {formatCurrency(detalle.cantidad * detalle.precio_unitario)}
                          </div>
                        </div>

                        <!-- Monto Reembolso Ajustado -->
                        <div>
                          <label class="block text-xs font-medium text-slate-700 mb-1"
                            >Reembolso <span class="text-xs text-slate-500">(Ajustable)</span></label
                          >
                          <input
                            type="number"
                            bind:value={detalle.monto_reembolso_ajustado}
                            on:input={() => {
                              detallesDevolucion = [...detallesDevolucion];
                            }}
                            min="0"
                            max={detalle.cantidad * detalle.precio_unitario}
                            step="0.01"
                            placeholder={formatCurrency(detalle.cantidad * detalle.precio_unitario)}
                            class="block w-full px-3 py-1.5 border border-green-300 rounded-lg text-sm font-semibold text-green-700 focus:ring-2 focus:ring-green-500"
                          />
                          <div class="text-xs text-slate-500 mt-1">
                            Ajusta el reembolso manualmente
                          </div>
                        </div>
                      </div>

                      <!-- Observaciones del producto -->
                      <div class="mt-3">
                        <label class="block text-xs font-medium text-slate-700 mb-1"
                          >Observaciones (opcional)</label
                        >
                        <input
                          type="text"
                          bind:value={detalle.observaciones}
                          placeholder="Detalles específicos sobre este producto..."
                          class="block w-full px-3 py-1.5 border border-slate-200 rounded-lg text-sm"
                        />
                      </div>
                    </div>
                  {/each}
                </div>
              </div>
            {:else}
              <div class="text-center py-8 px-4 bg-slate-50 rounded-lg">
                <Package class="mx-auto h-10 w-10 text-slate-400 mb-3" />
                <p class="text-sm text-slate-600">
                  No hay productos seleccionados para devolución
                </p>
                <p class="text-xs text-slate-500 mt-1">
                  Agregue productos de la lista superior
                </p>
              </div>
            {/if}
          </div>
        {/if}
      </div>

      <!-- Step 3: Devolution Details -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <div class="flex items-center gap-2 mb-4">
          <div
            class="flex items-center justify-center w-8 h-8 rounded-full bg-primary-100 text-primary-700 font-semibold text-sm"
          >
            3
          </div>
          <h2 class="text-lg font-semibold text-slate-900">
            Detalles de la Devolución
          </h2>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <!-- Motivo -->
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-2"
              >Motivo de la devolución <span class="text-red-500">*</span></label
            >
            <select
              bind:value={motivo}
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
            >
              {#each motivoOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
          </div>

          <!-- Método de Reembolso -->
          <div>
            <label class="block text-sm font-medium text-slate-700 mb-2"
              >Método de reembolso <span class="text-red-500">*</span></label
            >
            <select
              bind:value={metodoReembolso}
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
            >
              {#each metodoReembolsoOptions as option}
                <option value={option.value}>{option.label}</option>
              {/each}
            </select>
          </div>

          <!-- Descripción -->
          <div class="md:col-span-2">
            <label class="block text-sm font-medium text-slate-700 mb-2"
              >Descripción (opcional)</label
            >
            <textarea
              bind:value={descripcion}
              rows="3"
              placeholder="Describa brevemente la situación que motiva la devolución..."
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
            ></textarea>
          </div>

          <!-- Observaciones -->
          <div class="md:col-span-2">
            <label class="block text-sm font-medium text-slate-700 mb-2"
              >Observaciones adicionales (opcional)</label
            >
            <textarea
              bind:value={observaciones}
              rows="2"
              placeholder="Cualquier información adicional relevante..."
              class="block w-full px-3 py-2.5 border border-slate-200 rounded-xl focus:ring-2 focus:ring-primary-500/20 focus:border-primary-500 text-sm transition-all duration-200 bg-white"
            ></textarea>
          </div>
        </div>
      </div>

      <!-- Summary and Actions -->
      <div class="bg-white rounded-lg border border-gray-200 p-6 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-semibold text-slate-900">Resumen</h3>
          <div class="text-right">
            <div class="text-sm text-slate-600">Total a reembolsar</div>
            <div class="text-2xl font-bold text-slate-900">
              {formatCurrency(totalDevolucion)}
            </div>
          </div>
        </div>

        <div class="flex gap-3 justify-end pt-4 border-t border-slate-200">
          <button
            on:click={handleCancel}
            disabled={saving}
            class="px-6 py-2.5 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 hover:bg-slate-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Cancelar
          </button>
          <button
            on:click={handleSubmit}
            disabled={saving || detallesDevolucion.length === 0}
            class="inline-flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-primary-600 to-primary-700 text-white text-sm font-medium rounded-xl hover:from-primary-700 hover:to-primary-800 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-offset-2 transition-all duration-200 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
          >
            {#if saving}
              <LoadingSpinner />
              <span>Guardando...</span>
            {:else}
              <Save class="h-4 w-4" />
              <span>Crear Devolución</span>
            {/if}
          </button>
        </div>
      </div>
    {/if}
  </div>
</div>
