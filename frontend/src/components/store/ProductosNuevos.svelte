<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo } from '../../lib/api/catalog';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  export let titulo = '✨ Productos Nuevos';
  export let subtitulo = 'Los últimos productos agregados a nuestro catálogo';
  export let limite = 6;
  export let mostrarVerTodos = true;

  let productos: ProductoCatalogo[] = [];
  let loading = true;
  let error: string | null = null;

  async function cargarProductosNuevos() {
    try {
      loading = true;
      error = null;

      // Obtener productos nuevos (ordenados por fecha de creación descendente)
      const productos_nuevos = await catalogAPI.getProductosNuevos(limite);
      productos = productos_nuevos;

    } catch (err) {
      console.error('Error al cargar productos nuevos:', err);
      error = err instanceof Error ? err.message : 'Error al cargar productos nuevos';
    } finally {
      loading = false;
    }
  }

  onMount(() => {
    cargarProductosNuevos();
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
        href="/productos?orden=fecha&direccion=desc"
        class="mt-4 lg:mt-0 inline-flex items-center text-primary-600 hover:text-primary-700 font-medium transition-colors group"
      >
        Ver todos los nuevos
        <svg class="w-5 h-5 ml-2 transform group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
        </svg>
      </a>
    {/if}
  </div>

  <!-- Contenido -->
  {#if loading}
    <!-- Estado de carga -->
    <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-3 gap-4 lg:gap-6">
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
      <h3 class="text-red-800 font-medium mb-2">Error al cargar productos nuevos</h3>
      <p class="text-red-600 text-sm mb-4">{error}</p>
      <button
        on:click={cargarProductosNuevos}
        class="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        Intentar de nuevo
      </button>
    </div>

  {:else if productos.length === 0}
    <!-- Estado vacío -->
    <div class="bg-surface-50 border border-surface-200 rounded-lg p-12 text-center">
      <div class="text-surface-400 text-5xl mb-4">✨</div>
      <h3 class="text-surface-900 font-medium mb-2">No hay productos nuevos</h3>
      <p class="text-surface-600 text-sm">Los productos nuevos aparecerán aquí cuando se agreguen al catálogo.</p>
    </div>

  {:else}
    <!-- Grid de productos -->
    <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-3 gap-4 lg:gap-6">
      {#each productos as producto}
        <div class="relative">
          <!-- Badge de "Nuevo" -->
          <div class="absolute top-2 left-2 z-10">
            <span class="bg-accent-500 text-white text-xs font-bold px-2 py-1 rounded-full shadow-sm">
              NUEVO
            </span>
          </div>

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
            isNew={true}
            isFeatured={false}
            slug={producto.slug || `producto-${producto.id}`}
            brand={producto.marca || ''}
            category={producto.clase_id?.toString() || ''}
            codigo={producto.codigo}
            imagenes={producto.imagenes || []}
            size="md"
            showQuickView={true}
            showWishlist={true}
          />
        </div>
      {/each}
    </div>

    <!-- Botón adicional en móvil -->
    {#if mostrarVerTodos}
      <div class="flex justify-center mt-8 lg:hidden">
        <a
          href="/productos?orden=fecha&direccion=desc"
          class="bg-primary-600 hover:bg-primary-700 text-white px-6 py-3 rounded-lg font-medium transition-colors inline-flex items-center"
        >
          Ver todos los nuevos
          <svg class="w-5 h-5 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
          </svg>
        </a>
      </div>
    {/if}
  {/if}
</section>