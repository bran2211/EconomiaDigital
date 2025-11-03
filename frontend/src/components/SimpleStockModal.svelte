<script lang="ts">
  import { onMount, createEventDispatcher } from 'svelte';
  import { 
    X, 
    MapPin,
    Package,
    AlertTriangle,
    TrendingUp,
    TrendingDown,
    Plus,
    Edit3,
    ArrowRightLeft,
    Save,
    Building2
  } from 'lucide-svelte';
  import { stockAPI, type StockSucursal, type StockResumen } from '../lib/api/stock';
  import { branchesAPI, type Branch } from '../lib/api/branches';
  import { productosAPI, type Producto } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let producto_id: number;
  
  const dispatch = createEventDispatcher();
  
  let loading = false;
  let producto: Producto | null = null;
  let stocksPorSucursal: StockSucursal[] = [];
  let sucursales: Branch[] = [];
  let resumenStock: StockResumen | null = null;
  
  // Estado para los formularios
  let showInitializeForm = false;
  let showAdjustForm = false;
  let showTransferForm = false;
  let selectedStockForAdjust: StockSucursal | null = null;
  let selectedStockForTransfer: StockSucursal | null = null;
  
  // Datos de los formularios
  let initializeForm = {
    branch_id: '',
    cantidad: 0,
    stock_minimo: 0,
    stock_maximo: 0,
    motivo: ''
  };
  
  let adjustForm = {
    cantidad: 0,
    motivo: ''
  };
  
  let transferForm = {
    branch_id_destino: '',
    cantidad: 0,
    motivo: '',
    referencia: '',
    observaciones: ''
  };

  const close = () => {
    dispatch('close');
  };

  const handleStockUpdated = () => {
    // Emitir evento cuando se actualice el stock
    dispatch('stockUpdated');
  };

  const loadData = async () => {
    loading = true;
    try {
      const [productoResponse, stocksResponse, sucursalesResponse, resumenResponse] = await Promise.all([
        productosAPI.getById(producto_id),
        stockAPI.getStockProductoTodasSucursales(producto_id).catch(() => []),
        branchesAPI.getSucursalesFromProductos().catch(() => []), // Usar método temporal
        stockAPI.getResumenStockProducto(producto_id).catch(() => null)
      ]);
      
      producto = productoResponse;
      stocksPorSucursal = stocksResponse;
      sucursales = sucursalesResponse;
      resumenStock = resumenResponse;
      
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar datos',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  };

  const getSucursalName = (branch_id: number) => {
    return sucursales.find(s => s.id === branch_id)?.name || 'Sucursal desconocida';
  };

  const getStockStatusColor = (stock: any) => {
    if (stock.esta_sin_stock || stock.cantidad === 0) return 'text-red-600 bg-red-50 border-red-200';
    if (stock.tiene_stock_bajo || (stock.stock_minimo && stock.cantidad <= stock.stock_minimo)) return 'text-yellow-600 bg-yellow-50 border-yellow-200';
    return 'text-green-600 bg-green-50 border-green-200';
  };

  const getStockIcon = (stock: any) => {
    if (stock.esta_sin_stock || stock.cantidad === 0) return AlertTriangle;
    if (stock.tiene_stock_bajo || (stock.stock_minimo && stock.cantidad <= stock.stock_minimo)) return TrendingDown;
    return TrendingUp;
  };

  // Funciones para manejar formularios
  const openInitializeForm = () => {
    initializeForm = {
      branch_id: '',
      cantidad: 0,
      stock_minimo: 0,
      stock_maximo: 0,
      motivo: 'Inicialización de stock'
    };
    showInitializeForm = true;
    showAdjustForm = false;
    showTransferForm = false;
  };

  const openAdjustForm = (stock: StockSucursal) => {
    selectedStockForAdjust = stock;
    adjustForm = {
      cantidad: 0,
      motivo: 'Ajuste de stock'
    };
    showAdjustForm = true;
    showInitializeForm = false;
    showTransferForm = false;
  };

  const openTransferForm = (stock: StockSucursal) => {
    selectedStockForTransfer = stock;
    transferForm = {
      branch_id_destino: '',
      cantidad: 0,
      motivo: 'Transferencia entre sucursales',
      referencia: '',
      observaciones: ''
    };
    showTransferForm = true;
    showInitializeForm = false;
    showAdjustForm = false;
  };

  const closeAllForms = () => {
    showInitializeForm = false;
    showAdjustForm = false;
    showTransferForm = false;
    selectedStockForAdjust = null;
    selectedStockForTransfer = null;
  };

  // Obtener sucursales disponibles para inicializar stock
  const getSucursalesDisponibles = () => {
    // Mostrar todas las sucursales activas (permite agregar stock en cualquier sucursal)
    return sucursales.filter(s => s.is_active !== false);
  };

  // Obtener sucursales disponibles para transferencia
  const getSucursalesParaTransferencia = () => {
    if (!selectedStockForTransfer) return [];
    return sucursales.filter(s => s.id !== selectedStockForTransfer.branch_id);
  };

  // Funciones para enviar datos
  const handleInitializeStock = async () => {
    if (!initializeForm.branch_id || initializeForm.cantidad < 0) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Por favor completa todos los campos requeridos',
        duration: 5000
      });
      return;
    }

    try {
      loading = true;
      await stockAPI.inicializarStock(
        producto_id,
        parseInt(initializeForm.branch_id),
        initializeForm.cantidad,
        initializeForm.motivo,
        initializeForm.stock_minimo || undefined,
        initializeForm.stock_maximo || undefined
      );

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Stock inicializado correctamente',
        duration: 3000
      });

      closeAllForms();
      await loadData();
      handleStockUpdated();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al inicializar stock',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  };

  const handleAdjustStock = async () => {
    if (!selectedStockForAdjust || !adjustForm.motivo) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Por favor completa todos los campos requeridos',
        duration: 5000
      });
      return;
    }

    try {
      loading = true;
      await stockAPI.ajustarStock(
        producto_id,
        selectedStockForAdjust.branch_id,
        {
          cantidad: adjustForm.cantidad,
          motivo: adjustForm.motivo
        }
      );

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: 'Stock ajustado correctamente',
        duration: 3000
      });

      closeAllForms();
      await loadData();
      handleStockUpdated();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al ajustar stock',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  };

  const handleTransferStock = async () => {
    if (!selectedStockForTransfer || !transferForm.branch_id_destino || transferForm.cantidad <= 0) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'Por favor completa todos los campos requeridos',
        duration: 5000
      });
      return;
    }

    if (transferForm.cantidad > selectedStockForTransfer.cantidad) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'La cantidad a transferir no puede ser mayor al stock disponible',
        duration: 5000
      });
      return;
    }

    try {
      loading = true;
      const result = await stockAPI.transferirStock(producto_id, {
        branch_id_origen: selectedStockForTransfer.branch_id,
        branch_id_destino: parseInt(transferForm.branch_id_destino),
        cantidad: transferForm.cantidad,
        motivo: transferForm.motivo,
        referencia: transferForm.referencia,
        observaciones: transferForm.observaciones
      });

      notifications.add({
        type: 'success',
        title: 'Éxito',
        message: result.message,
        duration: 3000
      });

      closeAllForms();
      await loadData();
      handleStockUpdated();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al transferir stock',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  };

  onMount(() => {
    loadData();
  });
</script>

<!-- Modal Overlay -->
<div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[80vh] overflow-hidden flex flex-col">
    
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-slate-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center">
          <Package class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 class="text-xl font-semibold text-slate-900">Stock por Sucursales</h2>
          <p class="text-sm text-slate-600">
            {producto?.nombre || 'Cargando...'} #{producto?.codigo || ''}
          </p>
        </div>
      </div>
      
      <button
        on:click={close}
        class="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
      >
        <X class="h-5 w-5" />
      </button>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-auto">
      {#if loading}
        <div class="flex items-center justify-center h-64">
          <LoadingSpinner />
        </div>
      {:else}
        
        <!-- Summary Section -->
        {#if resumenStock}
          <div class="p-6 bg-gradient-to-r from-slate-50 to-slate-100 border-b border-slate-200">
            <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div class="text-center">
                <div class="text-2xl font-bold text-slate-900">{resumenStock.stock_total}</div>
                <div class="text-sm text-slate-600">Stock Total</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-bold text-green-600">{resumenStock.sucursales_con_stock}</div>
                <div class="text-sm text-slate-600">Con Stock</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-bold text-red-600">{resumenStock.sucursales_sin_stock}</div>
                <div class="text-sm text-slate-600">Sin Stock</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-bold text-yellow-600">{resumenStock.alertas.length}</div>
                <div class="text-sm text-slate-600">Alertas</div>
              </div>
            </div>
            
            {#if resumenStock.alertas.length > 0}
              <div class="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
                <div class="flex items-center space-x-2">
                  <AlertTriangle class="h-4 w-4 text-yellow-600 flex-shrink-0" />
                  <div class="text-sm">
                    <div class="font-medium text-yellow-800">Alertas:</div>
                    <ul class="text-yellow-700 text-xs mt-1 space-y-0.5">
                      {#each resumenStock.alertas as alerta}
                        <li>• {alerta}</li>
                      {/each}
                    </ul>
                  </div>
                </div>
              </div>
            {/if}
          </div>
        {/if}

        <!-- Management Actions -->
        <div class="p-4 bg-slate-50 border-b border-slate-200">
          <div class="flex flex-wrap gap-3">
            <button
              on:click={openInitializeForm}
              class="inline-flex items-center px-3 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
            >
              <Plus class="h-4 w-4 mr-2" />
              Agregar Stock
            </button>
            
            {#if stocksPorSucursal.length > 0}
              <div class="text-xs text-slate-500 self-center mx-2">
                • Gestiona el stock por sucursal usando los botones de cada fila
              </div>
            {/if}
          </div>
        </div>

        <!-- Forms Section -->
        {#if showInitializeForm || showAdjustForm || showTransferForm}
          <div class="p-6 bg-blue-50 border-b border-blue-200">
            
            <!-- Initialize Stock Form -->
            {#if showInitializeForm}
              <div class="mb-6">
                <div class="flex items-center justify-between mb-4">
                  <h3 class="text-lg font-semibold text-slate-900 flex items-center">
                    <Plus class="h-5 w-5 mr-2 text-blue-600" />
                    Agregar Stock en Sucursal
                  </h3>
                  <button on:click={closeAllForms} class="text-slate-400 hover:text-slate-600">
                    <X class="h-5 w-5" />
                  </button>
                </div>
                
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Sucursal *</label>
                    <select bind:value={initializeForm.branch_id} class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500">
                      <option value="">Selecciona una sucursal...</option>
                      {#each getSucursalesDisponibles() as sucursal}
                        <option value={sucursal.id}>{sucursal.name}</option>
                      {/each}
                    </select>
                  </div>
                  
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Cantidad *</label>
                    <input 
                      type="number" 
                      min="0" 
                      bind:value={initializeForm.cantidad} 
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500" 
                      placeholder="Cantidad inicial"
                    />
                  </div>
                </div>
                
                <div class="flex justify-end space-x-3 mt-6">
                  <button 
                    on:click={closeAllForms}
                    class="px-4 py-2 text-slate-600 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors"
                  >
                    Cancelar
                  </button>
                  <button 
                    on:click={handleInitializeStock}
                    disabled={loading}
                    class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 flex items-center"
                  >
                    <Plus class="h-4 w-4 mr-2" />
                    {loading ? 'Agregando...' : 'Agregar Stock'}
                  </button>
                </div>
              </div>
            {/if}
            
            <!-- Adjust Stock Form -->
            {#if showAdjustForm && selectedStockForAdjust}
              <div class="mb-6">
                <div class="flex items-center justify-between mb-4">
                  <h3 class="text-lg font-semibold text-slate-900 flex items-center">
                    <Edit3 class="h-5 w-5 mr-2 text-green-600" />
                    Ajustar Stock - {selectedStockForAdjust.sucursal_nombre || getSucursalName(selectedStockForAdjust.branch_id)}
                  </h3>
                  <button on:click={closeAllForms} class="text-slate-400 hover:text-slate-600">
                    <X class="h-5 w-5" />
                  </button>
                </div>
                
                <div class="bg-slate-100 p-3 rounded-lg mb-4 text-center">
                  <div class="text-sm text-slate-600">Stock actual: <span class="font-bold text-xl text-slate-900">{selectedStockForAdjust.cantidad}</span> unidades</div>
                </div>
                
                <div class="grid grid-cols-1 gap-4">
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Nueva Cantidad *</label>
                    <input 
                      type="number" 
                      min="0"
                      bind:value={adjustForm.cantidad} 
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500" 
                      placeholder="Nueva cantidad total"
                    />
                    <div class="text-xs text-slate-500 mt-1">Ingresa la cantidad final que deseas tener</div>
                  </div>
                </div>
                
                <div class="flex justify-end space-x-3 mt-6">
                  <button 
                    on:click={closeAllForms}
                    class="px-4 py-2 text-slate-600 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors"
                  >
                    Cancelar
                  </button>
                  <button 
                    on:click={handleAdjustStock}
                    disabled={loading}
                    class="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50 flex items-center"
                  >
                    <Save class="h-4 w-4 mr-2" />
                    {loading ? 'Actualizando...' : 'Actualizar Stock'}
                  </button>
                </div>
              </div>
            {/if}
            
            <!-- Transfer Stock Form -->
            {#if showTransferForm && selectedStockForTransfer}
              <div class="mb-6">
                <div class="flex items-center justify-between mb-4">
                  <h3 class="text-lg font-semibold text-slate-900 flex items-center">
                    <ArrowRightLeft class="h-5 w-5 mr-2 text-orange-600" />
                    Transferir Stock desde {selectedStockForTransfer.sucursal_nombre || getSucursalName(selectedStockForTransfer.branch_id)}
                  </h3>
                  <button on:click={closeAllForms} class="text-slate-400 hover:text-slate-600">
                    <X class="h-5 w-5" />
                  </button>
                </div>
                
                <div class="bg-slate-100 p-3 rounded-lg mb-4">
                  <div class="text-sm text-slate-600">Stock disponible: <span class="font-semibold text-slate-900">{selectedStockForTransfer.cantidad}</span></div>
                </div>
                
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Sucursal Destino</label>
                    <select bind:value={transferForm.branch_id_destino} class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500">
                      <option value="">Selecciona destino...</option>
                      {#each getSucursalesParaTransferencia() as sucursal}
                        <option value={sucursal.id}>{sucursal.name}</option>
                      {/each}
                    </select>
                  </div>
                  
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Cantidad</label>
                    <input 
                      type="number" 
                      min="1" 
                      max={selectedStockForTransfer.cantidad}
                      bind:value={transferForm.cantidad} 
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500" 
                      placeholder="Cantidad a transferir"
                    />
                  </div>
                  
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Referencia</label>
                    <input 
                      type="text" 
                      bind:value={transferForm.referencia} 
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500" 
                      placeholder="Número de referencia (opcional)"
                    />
                  </div>
                  
                  <div>
                    <label class="block text-sm font-medium text-slate-700 mb-2">Motivo</label>
                    <input 
                      type="text" 
                      bind:value={transferForm.motivo} 
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500" 
                      placeholder="Motivo de la transferencia"
                    />
                  </div>
                  
                  <div class="md:col-span-2">
                    <label class="block text-sm font-medium text-slate-700 mb-2">Observaciones</label>
                    <textarea 
                      bind:value={transferForm.observaciones} 
                      rows="2"
                      class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-orange-500" 
                      placeholder="Observaciones adicionales (opcional)"
                    ></textarea>
                  </div>
                </div>
                
                <div class="flex justify-end space-x-3 mt-6">
                  <button 
                    on:click={closeAllForms}
                    class="px-4 py-2 text-slate-600 bg-white border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors"
                  >
                    Cancelar
                  </button>
                  <button 
                    on:click={handleTransferStock}
                    disabled={loading}
                    class="px-4 py-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 transition-colors disabled:opacity-50 flex items-center"
                  >
                    <ArrowRightLeft class="h-4 w-4 mr-2" />
                    {loading ? 'Transfiriendo...' : 'Transferir Stock'}
                  </button>
                </div>
              </div>
            {/if}
          </div>
        {/if}

        <!-- Stock List -->
        <div class="p-6">
          {#if stocksPorSucursal.length === 0}
            <div class="flex flex-col items-center justify-center h-48">
              <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                <Package class="h-8 w-8 text-slate-400" />
              </div>
              <h3 class="text-lg font-semibold text-slate-900 mb-2">Sin stock inicializado</h3>
              <p class="text-slate-500 text-center mb-4">
                Este producto no tiene stock en ninguna sucursal.
              </p>
              <div class="text-sm text-slate-600 bg-blue-50 p-3 rounded-lg">
                <strong>Tip:</strong> Usa el botón "Inicializar Stock" arriba para agregar stock en sucursales
              </div>
            </div>
          {:else}
            <div class="space-y-4">
              {#each stocksPorSucursal as stock (stock.id)}
                {@const StockIcon = getStockIcon(stock)}
                <div class="border {getStockStatusColor(stock).split(' ')[2]} rounded-lg p-4">
                  <div class="flex items-center justify-between">
                    <div class="flex items-center space-x-3">
                      <MapPin class="h-5 w-5 text-slate-400" />
                      <div>
                        <h4 class="font-semibold text-slate-900">
                          {stock.sucursal_nombre || getSucursalName(stock.branch_id)}
                        </h4>
                        <div class="text-sm text-slate-600">
                          {#if stock.stock_minimo && stock.stock_maximo}
                            Rango: {stock.stock_minimo} - {stock.stock_maximo}
                          {:else}
                            ID Sucursal: {stock.branch_id}
                          {/if}
                        </div>
                      </div>
                    </div>
                    
                    <div class="flex items-center space-x-3">
                      <div class="text-right">
                        <div class="text-2xl font-bold {getStockStatusColor(stock).split(' ')[0]}">
                          {stock.cantidad}
                        </div>
                        {#if stock.tiene_stock_bajo || (stock.stock_minimo && stock.cantidad <= stock.stock_minimo)}
                          <div class="text-xs text-yellow-600">Stock bajo</div>
                        {:else if stock.esta_sin_stock || stock.cantidad === 0}
                          <div class="text-xs text-red-600">Sin stock</div>
                        {:else}
                          <div class="text-xs text-green-600">Disponible</div>
                        {/if}
                      </div>
                      
                      <div class="flex-shrink-0 flex items-center space-x-2">
                        <StockIcon class="h-6 w-6 {getStockStatusColor(stock).split(' ')[0]}" />
                        
                        <!-- Action buttons -->
                        <div class="flex space-x-1">
                          <button
                            on:click={() => openAdjustForm(stock)}
                            class="p-1.5 text-green-600 hover:text-green-700 hover:bg-green-50 rounded-lg transition-all duration-150"
                            title="Ajustar stock"
                          >
                            <Edit3 class="h-4 w-4" />
                          </button>
                          
                          {#if stock.cantidad > 0}
                            <button
                              on:click={() => openTransferForm(stock)}
                              class="p-1.5 text-orange-600 hover:text-orange-700 hover:bg-orange-50 rounded-lg transition-all duration-150"
                              title="Transferir stock"
                            >
                              <ArrowRightLeft class="h-4 w-4" />
                            </button>
                          {/if}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              {/each}
            </div>
          {/if}
        </div>

        <!-- Footer -->
        <div class="p-6 bg-slate-50 border-t border-slate-200">
          <div class="flex items-center justify-between">
            <div class="text-sm text-slate-600">
              Gestión completa de stock por sucursales
            </div>
            <button
              on:click={close}
              class="px-4 py-2 bg-slate-600 text-white text-sm font-medium rounded-lg hover:bg-slate-700 transition-colors"
            >
              Cerrar
            </button>
          </div>
        </div>
      {/if}
    </div>
  </div>
</div>