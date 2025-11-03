<script lang="ts">
  import { onMount } from 'svelte';
  import KardexDrawer from './KardexDrawer.svelte';
  import { API_BASE_URL } from '../config/env';

  let productos: any[] = [];
  let loading = false;
  let error = '';

  // Kardex drawer state
  let showKardexDrawer = false;
  let kardexProductId: number | null = null;

  onMount(async () => {
    await loadProductos();
  });

  async function loadProductos() {
    loading = true;
    error = '';
    
    try {
      const response = await fetch(`${API_BASE_URL}/productos/`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        }
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      if (data.productos && Array.isArray(data.productos)) {
        productos = data.productos;
      } else {
        productos = [];
        console.warn('⚠️ No productos array found in response');
      }

    } catch (err) {
      console.error('❌ Error loading productos:', err);
      error = err.message || 'Error desconocido';
      productos = [];
    } finally {
      loading = false;
    }
  }

  function formatCurrency(value: number | string): string {
    const num = typeof value === 'string' ? parseFloat(value) : value;
    return `Q${num.toFixed(2)}`;
  }

  async function handleEdit(producto: any) {
    alert(`Editar producto: ${producto.nombre} - Función TODO`);
  }

  function handleKardex(producto: any) {
    kardexProductId = producto.id;
    showKardexDrawer = true;
  }

  async function handleDelete(producto: any) {
    if (confirm(`¿Eliminar ${producto.nombre}?`)) {
      try {
        const response = await fetch(`${API_BASE_URL}/productos/${producto.id}`, {
          method: 'DELETE',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          }
        });

        if (response.ok) {
          await loadProductos(); // Recargar lista
        } else {
          const errorData = await response.text();
          console.error('❌ Error al eliminar:', errorData);
          alert(`Error al eliminar: ${errorData}`);
        }
      } catch (err) {
        console.error('❌ Error:', err);
        alert(`Error: ${err.message}`);
      }
    }
  }

  async function handleActivate(producto: any) {
    const action = producto.is_status ? 'deactivate' : 'activate';
    const actionText = producto.is_status ? 'desactivar' : 'activar';
    
    if (confirm(`¿${actionText.charAt(0).toUpperCase() + actionText.slice(1)} ${producto.nombre}?`)) {
      try {
        const response = await fetch(`${API_BASE_URL}/productos/${producto.id}/${action}`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
          }
        });

        if (response.ok) {
          await loadProductos(); // Recargar lista
        } else {
          const errorData = await response.text();
          console.error('❌ Error al cambiar estado:', errorData);
          alert(`Error al ${actionText}: ${errorData}`);
        }
      } catch (err) {
        console.error('❌ Error:', err);
        alert(`Error: ${err.message}`);
      }
    }
  }
</script>

<div class="p-6">
  <div class="mb-6">
    <h1 class="text-3xl font-bold text-gray-900">Productos</h1>
    <p class="text-gray-600 mt-2">Gestiona el catálogo de productos</p>
  </div>

  <div class="mb-4 flex gap-4">
    <button 
      on:click={loadProductos}
      disabled={loading}
      class="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 disabled:opacity-50"
    >
      {loading ? 'Cargando...' : 'Recargar Productos'}
    </button>
    <button 
      on:click={() => alert('Nuevo producto - Función TODO')}
      class="bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600"
    >
      Nuevo Producto
    </button>
  </div>

  {#if loading}
    <div class="flex items-center justify-center py-8">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
      <span class="ml-2 text-gray-600">Cargando productos...</span>
    </div>
  {:else if error}
    <div class="bg-red-50 border border-red-200 rounded-md p-4 mb-4">
      <h3 class="text-red-800 font-semibold">Error al cargar productos</h3>
      <p class="text-red-600">{error}</p>
      <button 
        on:click={loadProductos}
        class="mt-2 bg-red-500 text-white px-3 py-1 rounded text-sm hover:bg-red-600"
      >
        Reintentar
      </button>
    </div>
  {:else if productos.length === 0}
    <div class="bg-yellow-50 border border-yellow-200 rounded-md p-4">
      <p class="text-yellow-800">No se encontraron productos</p>
    </div>
  {:else}
    <div class="bg-white shadow rounded-lg overflow-hidden">
      <div class="px-4 py-3 bg-gray-50 border-b">
        <h3 class="text-lg font-medium text-gray-900">
          Productos encontrados: {productos.length}
        </h3>
      </div>
      
      <div class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Código</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Nombre</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Marca</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Precio</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Stock</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Estado</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Acciones</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            {#each productos as producto (producto.id)}
              <tr class="hover:bg-gray-50">
                <td class="px-6 py-4 text-sm font-mono text-gray-900">{producto.codigo}</td>
                <td class="px-6 py-4 text-sm text-gray-900">{producto.nombre}</td>
                <td class="px-6 py-4 text-sm text-gray-500">{producto.marca || '-'}</td>
                <td class="px-6 py-4 text-sm font-semibold text-green-600">{formatCurrency(producto.precio_unitario)}</td>
                <td class="px-6 py-4 text-sm text-gray-900">{producto.saldo}</td>
                <td class="px-6 py-4">
                  <span class="px-2 inline-flex text-xs leading-5 font-semibold rounded-full {producto.is_status ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}">
                    {producto.is_status ? 'Activo' : 'Inactivo'}
                  </span>
                </td>
                <td class="px-6 py-4 text-sm text-gray-500">
                  <div class="flex space-x-2">
                    <button
                      on:click={() => handleEdit(producto)}
                      class="text-blue-600 hover:text-blue-800 font-medium"
                    >
                      Editar
                    </button>
                    <button
                      on:click={() => handleKardex(producto)}
                      class="text-green-600 hover:text-green-800 font-medium"
                    >
                      Kardex
                    </button>
                    <button 
                      on:click={() => handleActivate(producto)}
                      class="text-yellow-600 hover:text-yellow-800 font-medium"
                    >
                      {producto.is_status ? 'Desactivar' : 'Activar'}
                    </button>
                    <button 
                      on:click={() => handleDelete(producto)}
                      class="text-red-600 hover:text-red-800 font-medium"
                    >
                      Eliminar
                    </button>
                  </div>
                </td>
              </tr>
            {/each}
          </tbody>
        </table>
      </div>
    </div>
  {/if}

  <!-- Debug info -->
  <div class="mt-8 p-4 bg-gray-100 rounded">
    <h4 class="font-semibold text-gray-700 mb-2">Debug Info:</h4>
    <pre class="text-xs text-gray-600">
Loading: {loading}
Error: {error || 'none'}
Productos count: {productos.length}
API URL: {API_BASE_URL}/productos/
    </pre>
  </div>
</div>

<!-- Kardex Drawer -->
<KardexDrawer
  bind:open={showKardexDrawer}
  bind:productoId={kardexProductId}
  on:close={() => {
    showKardexDrawer = false;
    kardexProductId = null;
  }}
/>

<style>
  .animate-spin {
    animation: spin 1s linear infinite;
  }
  
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
</style>
