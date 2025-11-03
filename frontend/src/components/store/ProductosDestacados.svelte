<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo } from '../../lib/api/catalog';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let titulo = 'Productos Destacados';
  export let subtitulo = 'Los productos más populares de nuestra tienda';
  export let limite = 8;
  export let mostrarVerTodos = true;

  let productos: ProductoCatalogo[] = [];
  let loading = true;
  let error: string | null = null;

  // Función para formatear precio en quetzales
  function formatPrice(price: number): string {
    return new Intl.NumberFormat('es-GT', {
      style: 'currency',
      currency: 'GTQ',
      minimumFractionDigits: 2
    }).format(price / 100); // Asumiendo que el precio viene en centavos
  }

  async function cargarProductosDestacados() {
    try {
      loading = true;
      error = null;

      // Obtener productos más vendidos (por ahora usamos los más recientes)
      const productos_destacados = await catalogAPI.getProductosMasVendidos(limite);
      productos = productos_destacados;

    } catch (err) {
      console.error('Error al cargar productos destacados:', err);
      error = err instanceof Error ? err.message : 'Error al cargar productos';
    } finally {
      loading = false;
    }
  }

  onMount(() => {
    cargarProductosDestacados();
  });
</script>

<section class="mb-12">
  <!-- Header de la sección -->
  <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between mb-8">
    <div>
      <h2 class="text-2xl lg:text-3xl font-bold text-surface-900 mb-2">
        {titulo}
      </h2>
      <p class="text-surface-600">
        {subtitulo}
      </p>
    </div>

    {#if mostrarVerTodos && !loading && productos.length > 0}
      <a
        href="/productos"
        class="mt-4 lg:mt-0 inline-flex items-center text-primary-600 hover:text-primary-700 font-medium transition-colors group"
      >
        Ver todos los productos
        <svg class="w-5 h-5 ml-2 transform group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
        </svg>
      </a>
    {/if}
  </div>

  <!-- Contenido -->
  {#if loading}
    <!-- Estado de carga -->
    <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 lg:gap-6">
      {#each Array(limite) as _}
        <div class="bg-white rounded-lg border border-surface-200 p-4 animate-pulse">
          <div class="aspect-square bg-surface-200 rounded-lg mb-4"></div>
          <div class="space-y-2">
            <div class="h-4 bg-surface-200 rounded"></div>
            <div class="h-4 bg-surface-200 rounded w-3/4"></div>
            <div class="h-6 bg-surface-200 rounded w-1/2"></div>
          </div>
        </div>
      {/each}
    </div>

  {:else if error}
    <!-- Estado de error -->
    <div class="bg-red-50 border border-red-200 rounded-lg p-8 text-center">
      <div class="text-red-500 text-4xl mb-4">⚠️</div>
      <h3 class="text-red-800 font-medium mb-2">Error al cargar productos</h3>
      <p class="text-red-600 text-sm mb-4">{error}</p>
      <button
        on:click={cargarProductosDestacados}
        class="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        Intentar de nuevo
      </button>
    </div>

  {:else if productos.length === 0}
    <!-- Estado vacío -->
    <div class="bg-surface-50 border border-surface-200 rounded-lg p-12 text-center">
      <div class="text-surface-400 text-5xl mb-4">🛍️</div>
      <h3 class="text-surface-900 font-medium mb-2">No hay productos disponibles</h3>
      <p class="text-surface-600 text-sm">Los productos se mostrarán cuando estén disponibles en el inventario.</p>
    </div>

  {:else}
    <!-- Grid de productos -->
    <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 lg:gap-6">
      {#each productos as producto}
        <ProductCard
          client:load
          id={producto.id.toString()}
          name={producto.nombre}
          description={producto.descripcion || ''}
          price={Math.round(parseFloat(producto.precio_unitario) * 100)}
          originalPrice={null}
          image=""
          rating={4.5}
          reviewCount={0}
          inStock={producto.en_stock}
          stockCount={parseInt(producto.stock_disponible || producto.saldo || '0')}
          isNew={false}
          isFeatured={true}
          slug={producto.slug || `producto-${producto.id}`}
          brand={producto.marca || ''}
          category={producto.clase_id?.toString() || ''}
          codigo={producto.codigo}
          imagenes={producto.imagenes || []}
          size="sm"
          showQuickView={true}
          showWishlist={true}
        />
      {/each}
    </div>

    <!-- Botón adicional en móvil -->
    {#if mostrarVerTodos}
      <div class="flex justify-center mt-8 lg:hidden">
        <a
          href="/productos"
          class="bg-primary-600 hover:bg-primary-700 text-white px-6 py-3 rounded-lg font-medium transition-colors inline-flex items-center"
        >
          Ver todos los productos
          <svg class="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
          </svg>
        </a>
      </div>
    {/if}
  {/if}
</section>