<script lang="ts">
  import { onMount, createEventDispatcher } from 'svelte';
  import { 
    X, 
    Save, 
    RefreshCw, 
    Plus, 
    Minus,
    ArrowRightLeft,
    MapPin,
    Package,
    AlertTriangle,
    TrendingUp,
    Settings,
    History
  } from 'lucide-svelte';
  import { stockAPI, type StockSucursal, type StockResumen } from '../lib/api/stock';
  import { branchesAPI, type Branch } from '../lib/api/branches';
  import { productosAPI, type Producto } from '../lib/api/productos';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import ConfirmModal from './ConfirmModal.svelte';

  export let producto_id: number;
  
  const dispatch = createEventDispatcher();
  
  let loading = false;
  let saving = false;
  let producto: Producto | null = null;
  let stocksPorSucursal: StockSucursal[] = [];
  let sucursales: Branch[] = [];
  let resumenStock: StockResumen | null = null;
  
  // Transfer mode
  let showTransferMode = false;
  let transferOrigin: number | null = null;
  let transferDestination: number | null = null;
  let transferAmount = 1;
  let transferReason = '';
  
  // Edit mode
  let editingStocks: Record<number, { cantidad: number; stock_minimo?: number; stock_maximo?: number }> = {};
  let showConfirmSave = false;
  
  // Initialize mode
  let showInitializeMode = false;
  let initializeSucursal: number | null = null;
  let initializeAmount = 0;
  let initializeReason = 'Inicialización de stock';

  const close = () => {
    dispatch('close');
  };

  const loadData = async () => {
    loading = true;
    try {
      const [productoResponse, stocksResponse, sucursalesResponse] = await Promise.all([
        productosAPI.getById(producto_id),
        stockAPI.getStockProductoTodasSucursales(producto_id).catch(() => []),
        branchesAPI.getBranches({ is_active: true })
      ]);
      
      producto = productoResponse;
      stocksPorSucursal = stocksResponse;
      sucursales = sucursalesResponse;
      
      // Cargar resumen si hay stocks
      if (stocksResponse.length > 0) {
        resumenStock = await stockAPI.getResumenStockProducto(producto_id).catch(() => null);
      }
      
      // Inicializar editingStocks
      editingStocks = {};
      stocksPorSucursal.forEach(stock => {
        editingStocks[stock.branch_id] = {
          cantidad: stock.cantidad,
          stock_minimo: stock.stock_minimo || undefined,
          stock_maximo: stock.stock_maximo || undefined
        };
      });
      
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

  const getStockStatusColor = (stock: StockSucursal) => {
    if (stock.esta_sin_stock) return 'text-red-600 bg-red-50 border-red-200';
    if (stock.tiene_stock_bajo) return 'text-yellow-600 bg-yellow-50 border-yellow-200';
    return 'text-green-600 bg-green-50 border-green-200';
  };

  const updateStockValue = (branch_id: number, field: 'cantidad' | 'stock_minimo' | 'stock_maximo', value: number) => {
    if (!editingStocks[branch_id]) {
      editingStocks[branch_id] = { cantidad: 0 };
    }
    editingStocks[branch_id][field] = value;
  };

  const incrementStock = (branch_id: number, amount: number = 1) => {
    const current = editingStocks[branch_id]?.cantidad || 0;
    updateStockValue(branch_id, 'cantidad', Math.max(0, current + amount));
  };

  const saveAllChanges = async () => {
    if (!showConfirmSave) {
      showConfirmSave = true;
      return;
    }
    
    saving = true;
    showConfirmSave = false;
    
    try {
      const promises = [];
      
      for (const [branch_id_str, values] of Object.entries(editingStocks)) {
        const branch_id = parseInt(branch_id_str);
        const originalStock = stocksPorSucursal.find(s => s.branch_id === branch_id);
        
        if (originalStock && (
          originalStock.cantidad !== values.cantidad ||
          originalStock.stock_minimo !== values.stock_minimo ||
          originalStock.stock_maximo !== values.stock_maximo
        )) {
          promises.push(
            stockAPI.ajustarStock(producto_id, branch_id, {
              cantidad: values.cantidad,
              motivo: 'Ajuste masivo desde gestión de stock'
            })
          );
        }
      }
      
      if (promises.length > 0) {
        await Promise.all(promises);
        
        notifications.add({
          type: 'success',
          title: 'Stock actualizado',
          message: `Se actualizaron ${promises.length} sucursal(es) exitosamente`,
          duration: 3000
        });
        
        await loadData();
        dispatch('updated');
      } else {
        notifications.add({
          type: 'info',
          title: 'Sin cambios',
          message: 'No se detectaron cambios para guardar',
          duration: 2000
        });
      }
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al actualizar stock',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  };

  const executeTransfer = async () => {
    if (!transferOrigin || !transferDestination || transferAmount <= 0) return;
    
    saving = true;
    try {
      await stockAPI.transferirStock(producto_id, {
        branch_id_origen: transferOrigin,
        branch_id_destino: transferDestination,
        cantidad: transferAmount,
        motivo: transferReason || 'Transferencia entre sucursales'
      });
      
      notifications.add({
        type: 'success',
        title: 'Transferencia exitosa',
        message: `Se transfirieron ${transferAmount} unidades exitosamente`,
        duration: 3000
      });
      
      // Reset transfer mode
      showTransferMode = false;
      transferOrigin = null;
      transferDestination = null;
      transferAmount = 1;
      transferReason = '';
      
      await loadData();
      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error en transferencia',
        message: error instanceof Error ? error.message : 'Error al transferir stock',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  };

  const initializeStock = async () => {
    if (!initializeSucursal || initializeAmount <= 0) return;
    
    saving = true;
    try {
      await stockAPI.inicializarStock(producto_id, initializeSucursal, initializeAmount, initializeReason);
      
      notifications.add({
        type: 'success',
        title: 'Stock inicializado',
        message: `Se inicializó stock de ${initializeAmount} unidades en ${getSucursalName(initializeSucursal)}`,
        duration: 3000
      });
      
      // Reset initialize mode
      showInitializeMode = false;
      initializeSucursal = null;
      initializeAmount = 0;
      initializeReason = 'Inicialización de stock';
      
      await loadData();
      dispatch('updated');
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al inicializar stock',
        duration: 5000
      });
    } finally {
      saving = false;
    }
  };

  const getSucursalesWithoutStock = () => {
    const sucursalesConStock = new Set(stocksPorSucursal.map(s => s.branch_id));
    return sucursales.filter(s => !sucursalesConStock.has(s.id));
  };

  onMount(() => {
    loadData();
  });
</script>

<!-- Modal Overlay -->
<div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
  <div class="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-hidden flex flex-col">
    
    <!-- Header -->
    <div class="flex items-center justify-between p-6 border-b border-slate-200">
      <div class="flex items-center space-x-3">
        <div class="h-10 w-10 rounded-full bg-gradient-to-br from-blue-500 to-blue-600 flex items-center justify-center">
          <Package class="h-5 w-5 text-white" />
        </div>
        <div>
          <h2 class="text-xl font-semibold text-slate-900">Gestión de Stock</h2>
          <p class="text-sm text-slate-600">
            {producto?.nombre || 'Cargando...'} #{producto?.codigo || ''}
          </p>
        </div>
      </div>
      
      <div class="flex items-center space-x-2">
        <button
          on:click={() => loadData()}
          disabled={loading}
          class="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
          title="Actualizar"
        >
          <RefreshCw class="h-4 w-4 {loading ? 'animate-spin' : ''}" />
        </button>
        
        <button
          on:click={close}
          class="p-2 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded-lg transition-colors"
        >
          <X class="h-5 w-5" />
        </button>
      </div>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-hidden flex flex-col">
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
          </div>
        {/if}

        <!-- Action Buttons -->
        <div class="p-6 border-b border-slate-200">
          <div class="flex flex-wrap gap-3">
            <button
              on:click={() => showInitializeMode = !showInitializeMode}
              class="inline-flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 transition-colors"
            >
              <Plus class="h-4 w-4" />
              Inicializar Stock
            </button>
            
            <button
              on:click={() => showTransferMode = !showTransferMode}
              class="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors"
            >
              <ArrowRightLeft class="h-4 w-4" />
              Transferir Stock
            </button>
            
            <button
              on:click={saveAllChanges}
              disabled={saving}
              class="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 transition-colors disabled:opacity-50"
            >
              {#if saving}
                <RefreshCw class="h-4 w-4 animate-spin" />
              {:else}
                <Save class="h-4 w-4" />
              {/if}
              Guardar Cambios
            </button>
          </div>
        </div>

        <!-- Initialize Stock Mode -->
        {#if showInitializeMode}
          <div class="p-6 bg-green-50 border-b border-green-200">
            <h3 class="text-lg font-semibold text-green-800 mb-4">Inicializar Stock en Sucursal</h3>
            <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label class="block text-sm font-medium text-green-700 mb-2">Sucursal</label>
                <select
                  bind:value={initializeSucursal}
                  class="block w-full px-3 py-2 border border-green-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                >
                  <option value={null}>Seleccionar sucursal</option>
                  {#each getSucursalesWithoutStock() as sucursal}
                    <option value={sucursal.id}>{sucursal.name}</option>
                  {/each}
                </select>
              </div>
              
              <div>
                <label class="block text-sm font-medium text-green-700 mb-2">Cantidad</label>
                <input
                  bind:value={initializeAmount}
                  type="number"
                  min="0"
                  class="block w-full px-3 py-2 border border-green-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                />
              </div>
              
              <div>
                <label class="block text-sm font-medium text-green-700 mb-2">Motivo</label>
                <input
                  bind:value={initializeReason}
                  type="text"
                  class="block w-full px-3 py-2 border border-green-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-green-500"
                />
              </div>
              
              <div class="flex items-end">
                <button
                  on:click={initializeStock}
                  disabled={!initializeSucursal || initializeAmount <= 0 || saving}
                  class="w-full px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50"
                >
                  Inicializar
                </button>
              </div>
            </div>
          </div>
        {/if}

        <!-- Transfer Mode -->
        {#if showTransferMode}
          <div class="p-6 bg-blue-50 border-b border-blue-200">
            <h3 class="text-lg font-semibold text-blue-800 mb-4">Transferir Stock Entre Sucursales</h3>
            <div class="grid grid-cols-1 md:grid-cols-5 gap-4">
              <div>
                <label class="block text-sm font-medium text-blue-700 mb-2">Origen</label>
                <select
                  bind:value={transferOrigin}
                  class="block w-full px-3 py-2 border border-blue-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value={null}>Seleccionar origen</option>
                  {#each stocksPorSucursal.filter(s => s.cantidad > 0) as stock}
                    <option value={stock.branch_id}>
                      {getSucursalName(stock.branch_id)} ({stock.cantidad})
                    </option>
                  {/each}
                </select>
              </div>
              
              <div>
                <label class="block text-sm font-medium text-blue-700 mb-2">Destino</label>
                <select
                  bind:value={transferDestination}
                  class="block w-full px-3 py-2 border border-blue-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                >
                  <option value={null}>Seleccionar destino</option>
                  {#each stocksPorSucursal.filter(s => s.branch_id !== transferOrigin) as stock}
                    <option value={stock.branch_id}>
                      {getSucursalName(stock.branch_id)}
                    </option>
                  {/each}
                </select>
              </div>
              
              <div>
                <label class="block text-sm font-medium text-blue-700 mb-2">Cantidad</label>
                <input
                  bind:value={transferAmount}
                  type="number"
                  min="1"
                  max={transferOrigin ? stocksPorSucursal.find(s => s.branch_id === transferOrigin)?.cantidad || 0 : 0}
                  class="block w-full px-3 py-2 border border-blue-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              
              <div>
                <label class="block text-sm font-medium text-blue-700 mb-2">Motivo</label>
                <input
                  bind:value={transferReason}
                  type="text"
                  placeholder="Motivo opcional"
                  class="block w-full px-3 py-2 border border-blue-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                />
              </div>
              
              <div class="flex items-end">
                <button
                  on:click={executeTransfer}
                  disabled={!transferOrigin || !transferDestination || transferAmount <= 0 || saving}
                  class="w-full px-4 py-2 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
                >
                  Transferir
                </button>
              </div>
            </div>
          </div>
        {/if}

        <!-- Stock Table -->
        <div class="flex-1 overflow-auto">
          {#if stocksPorSucursal.length === 0}
            <div class="flex flex-col items-center justify-center h-64">
              <div class="h-16 w-16 rounded-full bg-slate-100 flex items-center justify-center mb-4">
                <Package class="h-8 w-8 text-slate-400" />
              </div>
              <h3 class="text-lg font-semibold text-slate-900 mb-2">Sin stock inicializado</h3>
              <p class="text-slate-500 text-center mb-4">
                Este producto no tiene stock en ninguna sucursal.<br>
                Usa "Inicializar Stock" para comenzar.
              </p>
              <button
                on:click={() => showInitializeMode = true}
                class="inline-flex items-center gap-2 px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 transition-colors"
              >
                <Plus class="h-4 w-4" />
                Inicializar Stock
              </button>
            </div>
          {:else}
            <div class="p-6">
              <div class="space-y-4">
                {#each stocksPorSucursal as stock (stock.id)}
                  <div class="border {getStockStatusColor(stock).split(' ')[2]} rounded-lg p-4">
                    <div class="flex items-center justify-between mb-3">
                      <div class="flex items-center space-x-3">
                        <MapPin class="h-5 w-5 text-slate-400" />
                        <div>
                          <h4 class="font-semibold text-slate-900">{getSucursalName(stock.branch_id)}</h4>
                          {#if stock.tiene_stock_bajo}
                            <div class="flex items-center space-x-1 text-yellow-600 text-sm">
                              <AlertTriangle class="h-3 w-3" />
                              <span>Stock bajo</span>
                            </div>
                          {:else if stock.esta_sin_stock}
                            <div class="flex items-center space-x-1 text-red-600 text-sm">
                              <AlertTriangle class="h-3 w-3" />
                              <span>Sin stock</span>
                            </div>
                          {/if}
                        </div>
                      </div>
                      
                      <div class="text-right">
                        <div class="text-sm text-slate-500">Actual: {stock.cantidad}</div>
                        <div class="text-xs text-slate-400">
                          Min: {stock.stock_minimo || 'N/A'} | Max: {stock.stock_maximo || 'N/A'}
                        </div>
                      </div>
                    </div>
                    
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <!-- Cantidad -->
                      <div>
                        <label class="block text-sm font-medium text-slate-700 mb-2">Cantidad</label>
                        <div class="flex items-center space-x-2">
                          <button
                            on:click={() => incrementStock(stock.branch_id, -1)}
                            class="p-1 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded"
                          >
                            <Minus class="h-4 w-4" />
                          </button>
                          <input
                            value={editingStocks[stock.branch_id]?.cantidad || 0}
                            on:input={(e) => updateStockValue(stock.branch_id, 'cantidad', parseInt(e.currentTarget.value) || 0)}
                            type="number"
                            min="0"
                            class="flex-1 px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 text-center"
                          />
                          <button
                            on:click={() => incrementStock(stock.branch_id, 1)}
                            class="p-1 text-slate-400 hover:text-slate-600 hover:bg-slate-100 rounded"
                          >
                            <Plus class="h-4 w-4" />
                          </button>
                        </div>
                      </div>
                      
                      <!-- Stock Mínimo -->
                      <div>
                        <label class="block text-sm font-medium text-slate-700 mb-2">Stock Mínimo</label>
                        <input
                          value={editingStocks[stock.branch_id]?.stock_minimo || ''}
                          on:input={(e) => updateStockValue(stock.branch_id, 'stock_minimo', parseInt(e.currentTarget.value) || 0)}
                          type="number"
                          min="0"
                          placeholder="Opcional"
                          class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                        />
                      </div>
                      
                      <!-- Stock Máximo -->
                      <div>
                        <label class="block text-sm font-medium text-slate-700 mb-2">Stock Máximo</label>
                        <input
                          value={editingStocks[stock.branch_id]?.stock_maximo || ''}
                          on:input={(e) => updateStockValue(stock.branch_id, 'stock_maximo', parseInt(e.currentTarget.value) || 0)}
                          type="number"
                          min="0"
                          placeholder="Opcional"
                          class="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
                        />
                      </div>
                    </div>
                  </div>
                {/each}
              </div>
            </div>
          {/if}
        </div>
      {/if}
    </div>
  </div>
</div>

<!-- Confirm Save Modal -->
{#if showConfirmSave}
  <ConfirmModal
    title="Confirmar cambios"
    message="¿Estás seguro de que deseas guardar todos los cambios de stock? Esta acción actualizará el inventario en todas las sucursales modificadas."
    confirmText="Guardar cambios"
    confirmClass="bg-primary-600 hover:bg-primary-700"
    icon={Save}
    iconClass="text-primary-600"
    on:confirm={saveAllChanges}
    on:cancel={() => { showConfirmSave = false; }}
  />
{/if}