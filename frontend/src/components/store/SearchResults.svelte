<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type BusquedaResponse } from '../../lib/api/catalog';
  import { formatPriceQuetzales } from '../../lib/utils/formatters';
  import { cartStore } from '../../lib/stores/cart';
  import Button from '../ui/Button.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let searchTerm = '';
  export let maxResults = 10;
  export let showAddToCart = true;

  let searchResults: BusquedaResponse | null = null;
  let isLoading = false;
  let error = '';
  let addingToCart: string[] = [];

  // Función para buscar productos
  async function searchProducts(term: string) {
    if (!term || term.trim().length < 2) {
      searchResults = null;
      return;
    }

    isLoading = true;
    error = '';

    try {
      searchResults = await catalogAPI.buscarProductos(term.trim(), maxResults);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Error al buscar productos';
      searchResults = null;
    } finally {
      isLoading = false;
    }
  }

  // Función para agregar al carrito
  async function addToCart(producto: any) {
    if (addingToCart.includes(producto.id.toString())) return;

    addingToCart = [...addingToCart, producto.id.toString()];

    try {
      // Verificar si el usuario está autenticado
      const token = localStorage.getItem('clienteToken');

      // Agregar al carrito local primero para feedback inmediato
      cartStore.addItem({
        id: producto.id.toString(),
        name: producto.nombre,
        price: Math.round(producto.precio_unitario * 100), // Convertir a centavos
        image: producto.imagen_principal || '/placeholder-product.svg'
      }, 1);

      // Si está autenticado, sincronizar con backend
      if (token) {
        await cartStore.addToBackend(producto.id.toString(), 1);
      }

    } catch (error) {
      console.error('Error adding to cart:', error);
    } finally {
      addingToCart = addingToCart.filter(id => id !== producto.id.toString());
    }
  }

  // Función para ir al producto
  function goToProduct(producto: any) {
    window.location.href = `/productos/producto-${producto.id}`;
  }

  // Función para generar URL de imagen con placeholder
  function getImageUrl(imageUrl?: string) {
    if (imageUrl && imageUrl.trim() !== '') {
      return imageUrl;
    }
    return '/placeholder-product.svg';
  }

  // Reactividad: buscar cuando cambie el término
  $: if (searchTerm) {
    searchProducts(searchTerm);
  }

  // Inicializar si ya hay un término de búsqueda
  onMount(() => {
    if (searchTerm) {
      searchProducts(searchTerm);
    }
  });
</script>

<div class="search-results">
  {#if isLoading}
    <div class="flex justify-center py-8">
      <LoadingSpinner size="md" />
      <span class="ml-2 text-surface-600">Buscando productos...</span>
    </div>
  {:else if error}
    <div class="text-center py-8">
      <div class="text-error-600 mb-2">
        <svg class="w-8 h-8 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      </div>
      <p class="text-surface-700 font-medium">Error al buscar</p>
      <p class="text-surface-500 text-sm">{error}</p>
      <Button
        variant="outline"
        size="sm"
        class="mt-3"
        on:click={() => searchProducts(searchTerm)}
      >
        Intentar nuevamente
      </Button>
    </div>
  {:else if searchResults && searchResults.resultados.length > 0}
    <div class="space-y-4">
      <!-- Header con información de resultados -->
      <div class="border-b border-surface-200 pb-4">
        <h3 class="text-lg font-semibold text-surface-900">
          Resultados de búsqueda
        </h3>
        <p class="text-surface-600 text-sm">
          {searchResults.total} resultado{searchResults.total !== 1 ? 's' : ''}
          para "{searchResults.termino_busqueda}"
        </p>
      </div>

      <!-- Lista de productos -->
      <div class="space-y-3">
        {#each searchResults.resultados as producto (producto.id)}
          <div class="flex items-center gap-4 p-4 bg-white border border-surface-200 rounded-lg hover:shadow-md transition-shadow group">
            <!-- Imagen del producto -->
            <div class="relative w-16 h-16 flex-shrink-0 bg-surface-100 rounded-md overflow-hidden cursor-pointer" on:click={() => goToProduct(producto)}>
              <img
                src={getImageUrl(producto.imagen_principal)}
                alt={producto.nombre}
                class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                loading="lazy"
                on:error={(e) => {
                  e.target.src = '/placeholder-product.svg';
                }}
              />
            </div>

            <!-- Información del producto -->
            <div class="flex-1 min-w-0">
              <h4 class="font-medium text-surface-900 hover:text-primary-600 transition-colors cursor-pointer truncate"
                  on:click={() => goToProduct(producto)}>
                {producto.nombre}
              </h4>
              <p class="text-sm text-surface-500 truncate">
                Código: {producto.codigo}
              </p>
              <div class="flex items-center gap-4 mt-1">
                <span class="font-semibold text-primary-600">
                  {formatPriceQuetzales(producto.precio_unitario)}
                </span>
                <span class="text-xs text-surface-500">
                  Stock: {producto.stock_disponible}
                </span>
              </div>
            </div>

            <!-- Acciones -->
            <div class="flex items-center gap-2 flex-shrink-0">
              {#if showAddToCart && producto.stock_disponible > 0}
                <Button
                  variant="primary"
                  size="sm"
                  disabled={addingToCart.includes(producto.id.toString())}
                  loading={addingToCart.includes(producto.id.toString())}
                  on:click={() => addToCart(producto)}
                >
                  {#if addingToCart.includes(producto.id.toString())}
                    <span class="text-xs">Agregando...</span>
                  {:else}
                    🛒
                  {/if}
                </Button>
              {:else if producto.stock_disponible <= 0}
                <Button variant="outline" size="sm" disabled>
                  Agotado
                </Button>
              {/if}

              <Button
                variant="outline"
                size="sm"
                on:click={() => goToProduct(producto)}
              >
                Ver
              </Button>
            </div>
          </div>
        {/each}
      </div>

      <!-- Footer con información adicional -->
      {#if searchResults.total > searchResults.resultados.length}
        <div class="text-center py-4">
          <p class="text-surface-600 text-sm mb-3">
            Mostrando {searchResults.resultados.length} de {searchResults.total} resultados
          </p>
          <Button
            variant="outline"
            size="sm"
            on:click={() => window.location.href = `/productos?search=${encodeURIComponent(searchTerm)}`}
          >
            Ver todos los resultados
          </Button>
        </div>
      {/if}
    </div>
  {:else if searchResults && searchResults.resultados.length === 0}
    <div class="text-center py-8">
      <div class="text-surface-400 mb-4">
        <svg class="w-12 h-12 mx-auto" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </div>
      <h3 class="text-lg font-medium text-surface-900 mb-2">
        No se encontraron productos
      </h3>
      <p class="text-surface-600 mb-4">
        No hay productos que coincidan con "{searchTerm}"
      </p>
      <div class="space-y-2 text-sm text-surface-500">
        <p>Sugerencias:</p>
        <ul class="list-disc list-inside space-y-1">
          <li>Verifica la ortografía</li>
          <li>Intenta con términos más generales</li>
          <li>Prueba con sinónimos</li>
        </ul>
      </div>
    </div>
  {:else if !searchTerm}
    <div class="text-center py-8 text-surface-500">
      <svg class="w-12 h-12 mx-auto mb-4 text-surface-300" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
      </svg>
      <p>Escribe algo para buscar productos</p>
    </div>
  {/if}
</div>

<style>
  .search-results {
    @apply w-full;
  }
</style>