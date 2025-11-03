<script lang="ts">
  import { onMount, createEventDispatcher } from 'svelte';
  import { 
    ChevronDown, 
    ChevronUp, 
    MapPin, 
    AlertTriangle,
    Package,
    Settings,
    TrendingUp,
    TrendingDown,
    Minus
  } from 'lucide-svelte';
  import { stockAPI, type StockSucursal, type StockResumen } from '../lib/api/stock';
  import { branchesAPI, type Branch } from '../lib/api/branches';
  import { notifications } from '../lib/stores/notifications';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let producto_id: number;
  export let stock_total: number;
  
  const dispatch = createEventDispatcher();
  
  let expanded = false;
  let loading = false;
  let stocksPorSucursal: StockSucursal[] = [];
  let sucursales: Branch[] = [];
  let resumenStock: StockResumen | null = null;

  const toggleExpanded = async () => {
    expanded = !expanded;
    
    if (expanded && stocksPorSucursal.length === 0) {
      await loadStockData();
    }
  };

  const loadStockData = async () => {
    if (loading) return;
    
    loading = true;
    try {
      const [stocksResponse, sucursalesResponse, resumenResponse] = await Promise.all([
        stockAPI.getStockProductoTodasSucursales(producto_id),
        branchesAPI.getBranches({ is_active: true }),
        stockAPI.getResumenStockProducto(producto_id).catch(() => null)
      ]);
      
      stocksPorSucursal = stocksResponse;
      sucursales = sucursalesResponse;
      resumenStock = resumenResponse;
      
      // Enriquecer stocks con información de sucursales
      stocksPorSucursal = stocksPorSucursal.map(stock => ({
        ...stock,
        sucursal_nombre: sucursales.find(s => s.id === stock.branch_id)?.name || 'Sucursal desconocida'
      }));
      
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: error instanceof Error ? error.message : 'Error al cargar stock por sucursales',
        duration: 5000
      });
    } finally {
      loading = false;
    }
  };

  const getStockStatusColor = (stock: StockSucursal) => {
    if (stock.esta_sin_stock) return 'text-red-600 bg-red-50';
    if (stock.tiene_stock_bajo) return 'text-yellow-600 bg-yellow-50';
    return 'text-green-600 bg-green-50';
  };

  const getStockStatusIcon = (stock: StockSucursal) => {
    if (stock.esta_sin_stock) return AlertTriangle;
    if (stock.tiene_stock_bajo) return TrendingDown;
    return TrendingUp;
  };

  const openStockManagement = () => {
    dispatch('manage-stock', { producto_id });
  };

  onMount(() => {
    // Pre-cargar sucursales para tener la información lista
    branchesAPI.getBranches({ is_active: true }).then(response => {
      sucursales = response;
    }).catch(console.warn);
  });
</script>

<div class="stock-sucursales">
  <!-- Toggle Button -->
  <button
    on:click={toggleExpanded}
    class="flex items-center justify-between w-full text-left p-2 rounded-lg hover:bg-slate-50 transition-colors duration-150 group"
  >
    <div class="flex items-center space-x-2">
      <div class="text-sm font-semibold text-slate-900">
        Stock Total: <span class="text-primary-600">{stock_total}</span>
      </div>
      {#if resumenStock && expanded}
        <div class="flex items-center space-x-1 text-xs text-slate-500">
          <MapPin class="h-3 w-3" />
          <span>{resumenStock.sucursales_con_stock} sucursales</span>
          {#if resumenStock.alertas.length > 0}
            <AlertTriangle class="h-3 w-3 text-yellow-500" />
          {/if}
        </div>
      {/if}
    </div>
    
    <div class="flex items-center space-x-1">
      <button
        on:click|stopPropagation={openStockManagement}
        class="p-1 text-slate-400 hover:text-primary-600 hover:bg-primary-50 rounded transition-colors duration-150 opacity-0 group-hover:opacity-100"
        title="Gestionar stock"
      >
        <Settings class="h-3.5 w-3.5" />
      </button>
      
      {#if expanded}
        <ChevronUp class="h-4 w-4 text-slate-400 group-hover:text-slate-600 transition-colors" />
      {:else}
        <ChevronDown class="h-4 w-4 text-slate-400 group-hover:text-slate-600 transition-colors" />
      {/if}
    </div>
  </button>

  <!-- Expanded Content -->
  {#if expanded}
    <div class="mt-2 ml-4 border-l border-slate-200 pl-4 space-y-2">
      {#if loading}
        <div class="flex items-center justify-center py-4">
          <LoadingSpinner size="sm" />
        </div>
      {:else if stocksPorSucursal.length === 0}
        <div class="text-center py-4">
          <div class="flex flex-col items-center">
            <div class="h-8 w-8 rounded-full bg-slate-100 flex items-center justify-center mb-2">
              <Package class="h-4 w-4 text-slate-400" />
            </div>
            <p class="text-sm text-slate-500 mb-2">Sin stock en sucursales</p>
            <button
              on:click={openStockManagement}
              class="text-xs text-primary-600 hover:text-primary-700 font-medium"
            >
              Inicializar stock
            </button>
          </div>
        </div>
      {:else}
        <!-- Stock por sucursales -->
        <div class="space-y-1.5">
          {#each stocksPorSucursal as stock (stock.id)}
            <div class="flex items-center justify-between p-2 rounded-md hover:bg-slate-50 transition-colors duration-150">
              <div class="flex items-center space-x-3">
                <div class="flex-shrink-0">
                  <div class="h-2 w-2 rounded-full {getStockStatusColor(stock).split(' ')[1]}"></div>
                </div>
                <div>
                  <div class="text-sm font-medium text-slate-900">
                    {stock.sucursal_nombre}
                  </div>
                  {#if stock.stock_minimo && stock.stock_maximo}
                    <div class="text-xs text-slate-500">
                      Rango: {stock.stock_minimo} - {stock.stock_maximo}
                    </div>
                  {/if}
                </div>
              </div>
              
              <div class="flex items-center space-x-2">
                <div class="text-right">
                  <div class="text-sm font-semibold {getStockStatusColor(stock).split(' ')[0]}">
                    {stock.cantidad}
                  </div>
                  {#if stock.tiene_stock_bajo}
                    <div class="text-xs text-yellow-600">Bajo</div>
                  {:else if stock.esta_sin_stock}
                    <div class="text-xs text-red-600">Sin stock</div>
                  {/if}
                </div>
                
                <div class="flex-shrink-0">
                  {#if stock.esta_sin_stock}
                    <AlertTriangle class="h-3.5 w-3.5 text-red-500" />
                  {:else if stock.tiene_stock_bajo}
                    <TrendingDown class="h-3.5 w-3.5 text-yellow-500" />
                  {:else}
                    <TrendingUp class="h-3.5 w-3.5 text-green-500" />
                  {/if}
                </div>
              </div>
            </div>
          {/each}
        </div>

        <!-- Alertas -->
        {#if resumenStock && resumenStock.alertas.length > 0}
          <div class="mt-3 p-2 bg-yellow-50 border border-yellow-200 rounded-md">
            <div class="flex items-center space-x-2">
              <AlertTriangle class="h-4 w-4 text-yellow-600 flex-shrink-0" />
              <div class="text-sm">
                <div class="font-medium text-yellow-800">Alertas de stock:</div>
                <ul class="text-yellow-700 text-xs mt-1 space-y-0.5">
                  {#each resumenStock.alertas as alerta}
                    <li>• {alerta}</li>
                  {/each}
                </ul>
              </div>
            </div>
          </div>
        {/if}

        <!-- Quick Actions -->
        <div class="mt-3 pt-2 border-t border-slate-200">
          <button
            on:click={openStockManagement}
            class="w-full text-center text-sm text-primary-600 hover:text-primary-700 font-medium py-1 px-2 rounded hover:bg-primary-50 transition-colors duration-150"
          >
            Gestionar stock completo
          </button>
        </div>
      {/if}
    </div>
  {/if}
</div>

<style>
  .stock-sucursales {
    @apply w-full;
  }
</style>