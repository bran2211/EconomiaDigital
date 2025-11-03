<script lang="ts">
  import { onMount } from 'svelte';
  import { umbralesStockAPI, type ProductoConStock, type UmbralStockCreate } from '../lib/api/umbralesStock';
  import { notifications } from '../lib/stores/notifications';
  import UmbralStockModal from './UmbralStockModal.svelte';
  import ToggleActivoButton from './ToggleActivoButton.svelte';
  import { AlertTriangle, CheckCircle, XCircle, Play, Search, Filter } from 'lucide-svelte';

  let productos: ProductoConStock[] = [];
  let productosFiltrados: ProductoConStock[] = [];
  let loading = true;
  let ejecutandoMonitoreo = false;
  let searchTerm = '';
  let filtroEstado: 'todos' | 'ok' | 'bajo' | 'critico' | 'sin_umbral' = 'todos';

  // Modal
  let showModal = false;
  let productoSeleccionado: ProductoConStock | null = null;
  let modoModal: 'crear' | 'editar' = 'crear';

  onMount(async () => {
    await cargarProductos();
  });

  async function cargarProductos() {
    try {
      loading = true;
      productos = await umbralesStockAPI.getProductosConUmbrales();
      aplicarFiltros();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudieron cargar los productos',
        duration: 5000
      });
      console.error('Error cargando productos:', error);
    } finally {
      loading = false;
    }
  }

  function aplicarFiltros() {
    let filtered = [...productos];

    // Filtro por búsqueda
    if (searchTerm) {
      const search = searchTerm.toLowerCase();
      filtered = filtered.filter(p =>
        p.producto_nombre.toLowerCase().includes(search)
      );
    }

    // Filtro por estado
    if (filtroEstado !== 'todos') {
      if (filtroEstado === 'sin_umbral') {
        filtered = filtered.filter(p => !p.tiene_umbral);
      } else {
        filtered = filtered.filter(p => p.estado === filtroEstado);
      }
    }

    productosFiltrados = filtered;
  }

  function abrirModalCrear(producto: ProductoConStock) {
    productoSeleccionado = producto;
    modoModal = 'crear';
    showModal = true;
  }

  function abrirModalEditar(producto: ProductoConStock) {
    productoSeleccionado = producto;
    modoModal = 'editar';
    showModal = true;
  }

  function cerrarModal() {
    showModal = false;
    productoSeleccionado = null;
  }

  async function handleGuardarUmbral() {
    await cargarProductos();
    cerrarModal();
  }

  async function toggleActivo(producto: ProductoConStock) {
    if (!producto.umbral_id) return;

    try {
      // Encontrar el producto en la lista original
      const productoOriginal = productos.find(p => p.producto_id === producto.producto_id);
      if (!productoOriginal) return;

      // Obtener el umbral actual
      const umbral = await umbralesStockAPI.getUmbralByProducto(producto.producto_id);
      if (!umbral) return;

      const activo = umbral.activo;

      if (activo) {
        await umbralesStockAPI.desactivarUmbral(producto.umbral_id);
        notifications.add({
          type: 'success',
          title: 'Monitoreo Desactivado',
          message: `Monitoreo desactivado para ${producto.producto_nombre}`,
          duration: 3000
        });
      } else {
        await umbralesStockAPI.activarUmbral(producto.umbral_id);
        notifications.add({
          type: 'success',
          title: 'Monitoreo Activado',
          message: `Monitoreo activado para ${producto.producto_nombre}`,
          duration: 3000
        });
      }

      await cargarProductos();
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo cambiar el estado del monitoreo',
        duration: 5000
      });
      console.error('Error toggle activo:', error);
    }
  }

  async function ejecutarMonitoreo() {
    try {
      ejecutandoMonitoreo = true;
      const response = await umbralesStockAPI.ejecutarMonitoreo();

      // El backend devuelve { message, stats }
      const stats = response.stats || response;

      notifications.add({
        type: 'success',
        title: 'Monitoreo Ejecutado',
        message: `Revisados: ${stats.productos_revisados} | Notificaciones: ${stats.notificaciones_creadas} | Bajo: ${stats.productos_stock_bajo} | Crítico: ${stats.productos_stock_critico}`,
        duration: 8000
      });

      // Recargar productos para actualizar la tabla
      await cargarProductos();

      // Esperar un momento para que el polling de notificaciones actualice
      setTimeout(() => {
        // Forzar actualización de notificaciones si es necesario
      }, 1000);
    } catch (error) {
      notifications.add({
        type: 'error',
        title: 'Error',
        message: 'No se pudo ejecutar el monitoreo',
        duration: 5000
      });
      console.error('Error ejecutando monitoreo:', error);
    } finally {
      ejecutandoMonitoreo = false;
    }
  }

  function getEstadoBadge(estado: 'ok' | 'bajo' | 'critico') {
    switch (estado) {
      case 'ok':
        return 'badge-success';
      case 'bajo':
        return 'badge-warning';
      case 'critico':
        return 'badge-danger';
    }
  }

  function getEstadoTexto(estado: 'ok' | 'bajo' | 'critico') {
    switch (estado) {
      case 'ok':
        return 'Stock OK';
      case 'bajo':
        return 'Stock Bajo';
      case 'critico':
        return 'Stock Crítico';
    }
  }

  // Estadísticas
  $: estadisticas = {
    total: productos.length,
    conUmbral: productos.filter(p => p.tiene_umbral).length,
    sinUmbral: productos.filter(p => !p.tiene_umbral).length,
    stockBajo: productos.filter(p => p.estado === 'bajo').length,
    stockCritico: productos.filter(p => p.estado === 'critico').length,
  };

  // Aplicar filtros cuando cambia búsqueda o filtro
  $: {
    searchTerm;
    filtroEstado;
    aplicarFiltros();
  }
</script>

<div class="umbrales-stock-page">
  <!-- Header -->
  <div class="page-header">
    <div>
      <h1 class="page-title">Umbrales de Stock</h1>
      <p class="page-description">
        Configura alertas automáticas cuando el stock de productos baje de ciertos niveles
      </p>
    </div>
    <button
      class="btn btn-primary"
      on:click={ejecutarMonitoreo}
      disabled={ejecutandoMonitoreo}
    >
      <Play size={18} />
      {ejecutandoMonitoreo ? 'Ejecutando...' : 'Ejecutar Monitoreo'}
    </button>
  </div>

  <!-- Estadísticas -->
  <div class="stats-grid">
    <div class="stat-card">
      <div class="stat-label">Total Productos</div>
      <div class="stat-value">{estadisticas.total}</div>
    </div>
    <div class="stat-card stat-success">
      <div class="stat-label">Con Umbral</div>
      <div class="stat-value">{estadisticas.conUmbral}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Sin Umbral</div>
      <div class="stat-value">{estadisticas.sinUmbral}</div>
    </div>
    <div class="stat-card stat-warning">
      <div class="stat-label">Stock Bajo</div>
      <div class="stat-value">{estadisticas.stockBajo}</div>
    </div>
    <div class="stat-card stat-danger">
      <div class="stat-label">Stock Crítico</div>
      <div class="stat-value">{estadisticas.stockCritico}</div>
    </div>
  </div>

  <!-- Filtros -->
  <div class="filters-section">
    <div class="search-box">
      <Search size={20} />
      <input
        type="text"
        placeholder="Buscar producto..."
        bind:value={searchTerm}
        class="search-input"
      />
    </div>

    <div class="filter-buttons">
      <button
        class="filter-btn"
        class:active={filtroEstado === 'todos'}
        on:click={() => filtroEstado = 'todos'}
      >
        Todos ({productos.length})
      </button>
      <button
        class="filter-btn filter-success"
        class:active={filtroEstado === 'ok'}
        on:click={() => filtroEstado = 'ok'}
      >
        OK ({productos.filter(p => p.estado === 'ok').length})
      </button>
      <button
        class="filter-btn filter-warning"
        class:active={filtroEstado === 'bajo'}
        on:click={() => filtroEstado = 'bajo'}
      >
        Bajo ({productos.filter(p => p.estado === 'bajo').length})
      </button>
      <button
        class="filter-btn filter-danger"
        class:active={filtroEstado === 'critico'}
        on:click={() => filtroEstado = 'critico'}
      >
        Crítico ({productos.filter(p => p.estado === 'critico').length})
      </button>
      <button
        class="filter-btn"
        class:active={filtroEstado === 'sin_umbral'}
        on:click={() => filtroEstado = 'sin_umbral'}
      >
        Sin Umbral ({productos.filter(p => !p.tiene_umbral).length})
      </button>
    </div>
  </div>

  <!-- Tabla -->
  {#if loading}
    <div class="loading-state">
      <div class="spinner"></div>
      <p>Cargando productos...</p>
    </div>
  {:else if productosFiltrados.length === 0}
    <div class="empty-state">
      <p>No se encontraron productos</p>
    </div>
  {:else}
    <div class="table-container">
      <table class="table">
        <thead>
          <tr>
            <th>Producto</th>
            <th class="text-center">Stock Actual</th>
            <th class="text-center">Umbral Mínimo</th>
            <th class="text-center">Umbral Crítico</th>
            <th class="text-center">Estado</th>
            <th class="text-center">Acciones</th>
          </tr>
        </thead>
        <tbody>
          {#each productosFiltrados as producto (producto.producto_id)}
            <tr>
              <td>
                <div class="product-name">{producto.producto_nombre}</div>
              </td>
              <td class="text-center">
                <span class="stock-badge" class:stock-low={producto.estado === 'bajo'} class:stock-critical={producto.estado === 'critico'}>
                  {producto.stock_actual}
                </span>
              </td>
              <td class="text-center">
                {#if producto.tiene_umbral}
                  <span class="umbral-value">{producto.umbral_minimo}</span>
                {:else}
                  <span class="text-muted">-</span>
                {/if}
              </td>
              <td class="text-center">
                {#if producto.tiene_umbral}
                  <span class="umbral-value">{producto.umbral_critico}</span>
                {:else}
                  <span class="text-muted">-</span>
                {/if}
              </td>
              <td class="text-center">
                {#if producto.tiene_umbral}
                  {#if !producto.umbral_activo}
                    <span class="badge badge-secondary" title="Umbral configurado pero inactivo">
                      Monitoreo Inactivo
                    </span>
                  {:else}
                    <span class="badge {getEstadoBadge(producto.estado)}">
                      {getEstadoTexto(producto.estado)}
                    </span>
                  {/if}
                {:else}
                  <span class="badge badge-secondary">Sin Umbral</span>
                {/if}
              </td>
              <td class="text-center">
                <div class="action-buttons">
                  {#if producto.tiene_umbral}
                    <button
                      class="btn btn-sm btn-outline"
                      on:click={() => abrirModalEditar(producto)}
                      title="Editar umbral"
                    >
                      Editar
                    </button>
                    <ToggleActivoButton {producto} on:toggle={() => cargarProductos()} />
                  {:else}
                    <button
                      class="btn btn-sm btn-primary"
                      on:click={() => abrirModalCrear(producto)}
                      title="Configurar nuevo umbral"
                    >
                      Configurar
                    </button>
                  {/if}
                </div>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</div>

<!-- Modal -->
{#if showModal && productoSeleccionado}
  <UmbralStockModal
    producto={productoSeleccionado}
    modo={modoModal}
    on:close={cerrarModal}
    on:guardar={handleGuardarUmbral}
  />
{/if}

<style>
  .umbrales-stock-page {
    padding: 24px;
    max-width: 1400px;
    margin: 0 auto;
  }

  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 24px;
  }

  .page-title {
    font-size: 28px;
    font-weight: 700;
    color: #111827;
    margin: 0 0 8px 0;
  }

  .page-description {
    font-size: 14px;
    color: #6b7280;
    margin: 0;
  }

  /* Stats Grid */
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
  }

  .stat-card {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 16px;
    text-align: center;
  }

  .stat-card.stat-success {
    border-color: #10b981;
    background: #f0fdf4;
  }

  .stat-card.stat-warning {
    border-color: #f59e0b;
    background: #fffbeb;
  }

  .stat-card.stat-danger {
    border-color: #ef4444;
    background: #fef2f2;
  }

  .stat-label {
    font-size: 13px;
    color: #6b7280;
    margin-bottom: 8px;
  }

  .stat-value {
    font-size: 24px;
    font-weight: 700;
    color: #111827;
  }

  /* Filters */
  .filters-section {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 24px;
  }

  .search-box {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;
    padding: 10px 14px;
    border: 1px solid #d1d5db;
    border-radius: 6px;
    background: #f9fafb;
  }

  .search-input {
    flex: 1;
    border: none;
    background: transparent;
    font-size: 14px;
    outline: none;
  }

  .filter-buttons {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .filter-btn {
    padding: 8px 16px;
    border: 1px solid #d1d5db;
    border-radius: 6px;
    background: white;
    font-size: 14px;
    color: #374151;
    cursor: pointer;
    transition: all 0.2s;
  }

  .filter-btn:hover {
    background: #f3f4f6;
  }

  .filter-btn.active {
    background: #3b82f6;
    color: white;
    border-color: #3b82f6;
  }

  .filter-btn.filter-success.active {
    background: #10b981;
    border-color: #10b981;
  }

  .filter-btn.filter-warning.active {
    background: #f59e0b;
    border-color: #f59e0b;
  }

  .filter-btn.filter-danger.active {
    background: #ef4444;
    border-color: #ef4444;
  }

  /* Table */
  .table-container {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    overflow: hidden;
  }

  .table {
    width: 100%;
    border-collapse: collapse;
  }

  .table thead {
    background: #f9fafb;
    border-bottom: 1px solid #e5e7eb;
  }

  .table th {
    padding: 12px 16px;
    text-align: left;
    font-size: 13px;
    font-weight: 600;
    color: #374151;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  .table td {
    padding: 16px;
    border-bottom: 1px solid #f3f4f6;
  }

  .table tr:last-child td {
    border-bottom: none;
  }

  .table tbody tr:hover {
    background: #f9fafb;
  }

  .text-center {
    text-align: center;
  }

  .text-muted {
    color: #9ca3af;
  }

  .product-name {
    font-weight: 500;
    color: #111827;
  }

  .stock-badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 12px;
    font-weight: 600;
    font-size: 14px;
    background: #f0fdf4;
    color: #10b981;
  }

  .stock-badge.stock-low {
    background: #fffbeb;
    color: #f59e0b;
  }

  .stock-badge.stock-critical {
    background: #fef2f2;
    color: #ef4444;
  }

  .umbral-value {
    font-weight: 500;
    color: #6b7280;
  }

  .badge {
    display: inline-block;
    padding: 4px 12px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
  }

  .badge-success {
    background: #d1fae5;
    color: #065f46;
  }

  .badge-warning {
    background: #fed7aa;
    color: #92400e;
  }

  .badge-danger {
    background: #fecaca;
    color: #991b1b;
  }

  .badge-secondary {
    background: #e5e7eb;
    color: #6b7280;
  }

  .action-buttons {
    display: flex;
    gap: 8px;
    justify-content: center;
  }

  /* Buttons */
  .btn {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 20px;
    border: none;
    border-radius: 6px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s;
  }

  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .btn-primary {
    background: #3b82f6;
    color: white;
  }

  .btn-primary:hover:not(:disabled) {
    background: #2563eb;
  }

  .btn-success {
    background: #10b981;
    color: white;
  }

  .btn-success:hover:not(:disabled) {
    background: #059669;
  }

  .btn-secondary {
    background: #6b7280;
    color: white;
  }

  .btn-secondary:hover:not(:disabled) {
    background: #4b5563;
  }

  .btn-sm {
    padding: 6px 12px;
    font-size: 13px;
  }

  .btn-outline {
    background: white;
    color: #3b82f6;
    border: 1px solid #3b82f6;
  }

  .btn-outline:hover {
    background: #3b82f6;
    color: white;
  }

  /* Loading & Empty States */
  .loading-state,
  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 64px;
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    color: #6b7280;
  }

  .spinner {
    width: 40px;
    height: 40px;
    border: 3px solid #e5e7eb;
    border-top-color: #3b82f6;
    border-radius: 50%;
    animation: spin 1s linear infinite;
    margin-bottom: 16px;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  /* Responsive */
  @media (max-width: 768px) {
    .umbrales-stock-page {
      padding: 16px;
    }

    .page-header {
      flex-direction: column;
      gap: 16px;
    }

    .stats-grid {
      grid-template-columns: repeat(2, 1fr);
    }

    .table-container {
      overflow-x: auto;
    }

    .table {
      min-width: 800px;
    }
  }
</style>
