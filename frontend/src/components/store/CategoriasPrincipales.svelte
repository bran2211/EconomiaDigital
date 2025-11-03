<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type CategoriaCatalogo } from '../../lib/api/catalog';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  let categorias: CategoriaCatalogo[] = [];
  let loading = true;
  let error: string | null = null;

  // Iconos para las categorías (mapeo básico)
  const iconosPorCategoria: Record<string, string> = {
    'electronico': '📱',
    'electronicos': '📱',
    'electrodomestico': '🏠',
    'electrodomesticos': '🏠',
    'hogar': '🛋️',
    'casa': '🏡',
    'cocina': '🍳',
    'audio': '🎵',
    'video': '📺',
    'computacion': '💻',
    'telefonia': '📞',
    'gaming': '🎮',
    'default': '📦'
  };

  function getIconoCategoria(nombre: string): string {
    const nombreLower = nombre.toLowerCase();

    // Buscar coincidencia exacta o parcial
    for (const [key, icono] of Object.entries(iconosPorCategoria)) {
      if (nombreLower.includes(key)) {
        return icono;
      }
    }

    return iconosPorCategoria.default;
  }

  function formatearConteoProductos(total: number): string {
    if (total === 1) return '1 producto';
    return `${total.toLocaleString()} productos`;
  }

  async function cargarCategorias() {
    try {
      loading = true;
      error = null;

      const response = await catalogAPI.getCategorias(true); // Solo categorías con productos
      categorias = response.categorias.slice(0, 6); // Máximo 6 categorías principales

    } catch (err) {
      console.error('Error al cargar categorías:', err);
      error = err instanceof Error ? err.message : 'Error al cargar categorías';
    } finally {
      loading = false;
    }
  }

  onMount(() => {
    cargarCategorias();
  });
</script>

{#if loading}
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
    {#each Array(6) as _}
      <div class="bg-white p-6 rounded-lg shadow-sm border border-surface-200 animate-pulse">
        <div class="w-8 h-8 bg-surface-200 rounded mb-3"></div>
        <div class="h-4 bg-surface-200 rounded mb-2"></div>
        <div class="h-3 bg-surface-200 rounded w-3/4 mb-4"></div>
        <div class="h-3 bg-surface-200 rounded w-1/2"></div>
      </div>
    {/each}
  </div>
{:else if error}
  <div class="bg-red-50 border border-red-200 rounded-lg p-6 mb-8">
    <div class="flex items-center">
      <div class="text-red-500 text-xl mr-3">⚠️</div>
      <div>
        <h3 class="text-red-800 font-medium">Error al cargar categorías</h3>
        <p class="text-red-600 text-sm mt-1">{error}</p>
        <button
          on:click={cargarCategorias}
          class="mt-3 text-red-700 hover:text-red-800 text-sm font-medium underline"
        >
          Intentar de nuevo
        </button>
      </div>
    </div>
  </div>
{:else if categorias.length === 0}
  <div class="bg-surface-50 border border-surface-200 rounded-lg p-8 mb-8 text-center">
    <div class="text-4xl mb-4">📦</div>
    <h3 class="text-surface-900 font-medium mb-2">No hay categorías disponibles</h3>
    <p class="text-surface-600 text-sm">Las categorías se mostrarán cuando tengamos productos disponibles.</p>
  </div>
{:else}
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
    {#each categorias as categoria}
      <div class="bg-white p-6 rounded-lg shadow-sm border border-surface-200 hover:shadow-md transition-shadow group">
        <div class="flex items-start justify-between mb-3">
          <div class="text-3xl">{getIconoCategoria(categoria.nombre)}</div>
          {#if categoria.total_productos}
            <span class="text-xs text-surface-500 bg-surface-100 px-2 py-1 rounded-full">
              {formatearConteoProductos(categoria.total_productos)}
            </span>
          {/if}
        </div>

        <h3 class="font-semibold text-surface-900 mb-2 group-hover:text-primary-600 transition-colors">
          {categoria.nombre}
        </h3>

        {#if categoria.descripcion}
          <p class="text-surface-600 text-sm mb-4 line-clamp-2">
            {categoria.descripcion}
          </p>
        {:else}
          <p class="text-surface-600 text-sm mb-4">
            Explora nuestra selección de {categoria.nombre.toLowerCase()}
          </p>
        {/if}

        <a
          href="/categorias/{categoria.id}"
          class="text-primary-600 hover:text-primary-700 text-sm font-medium group-hover:underline transition-all inline-flex items-center"
        >
          Ver productos
          <svg class="w-4 h-4 ml-1 transform group-hover:translate-x-0.5 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
          </svg>
        </a>
      </div>
    {/each}
  </div>
{/if}

<style>
  .line-clamp-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
</style>