<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo } from '../../lib/api/catalog';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  // Props
  export let currentProductId: string;
  export let categoryId: number | undefined = undefined;
  export let typeId: number | undefined = undefined;
  export let brand: string = '';
  export let maxProducts: number = 4;
  export let title: string = 'Productos relacionados';

  // Estados
  let relatedProducts: ProductoCatalogo[] = [];
  let loading = true;
  let error = '';

  // Función para cargar productos relacionados
  async function loadRelatedProducts() {
    loading = true;
    error = '';

    try {
      // Estrategia de búsqueda por prioridad:
      // 1. Misma categoría específica (tipo)
      // 2. Misma categoría general (clase)
      // 3. Misma marca
      // 4. Productos populares

      let products: ProductoCatalogo[] = [];

      // 1. Intentar por tipo específico
      if (typeId && products.length < maxProducts) {
        try {
          const response = await catalogAPI.getProductosPorTipo(typeId, {
            limit: maxProducts + 1, // +1 para filtrar el producto actual
            solo_disponibles: true,
            orden: 'fecha',
            direccion: 'desc'
          });
          products = response.productos.filter(p => p.id.toString() !== currentProductId);
        } catch (err) {
          console.warn('Error loading products by type:', err);
        }
      }

      // 2. Si no hay suficientes, intentar por categoría general
      if (categoryId && products.length < maxProducts) {
        try {
          const response = await catalogAPI.getProductosPorCategoria(categoryId, {
            limit: maxProducts + 1,
            solo_disponibles: true,
            orden: 'fecha',
            direccion: 'desc'
          });

          // Agregar productos que no estén ya incluidos
          const newProducts = response.productos.filter(p =>
            p.id.toString() !== currentProductId &&
            !products.some(existing => existing.id === p.id)
          );

          products = [...products, ...newProducts].slice(0, maxProducts);
        } catch (err) {
          console.warn('Error loading products by category:', err);
        }
      }

      // 3. Si aún no hay suficientes y hay marca, buscar por marca
      if (brand && products.length < maxProducts) {
        try {
          const response = await catalogAPI.getProductos({
            search: brand,
            limit: maxProducts + 1,
            solo_disponibles: true,
            orden: 'fecha',
            direccion: 'desc'
          });

          // Filtrar productos de la misma marca que no estén incluidos
          const brandProducts = response.productos.filter(p =>
            p.marca &&
            p.marca.toLowerCase().includes(brand.toLowerCase()) &&
            p.id.toString() !== currentProductId &&
            !products.some(existing => existing.id === p.id)
          );

          products = [...products, ...brandProducts].slice(0, maxProducts);
        } catch (err) {
          console.warn('Error loading products by brand:', err);
        }
      }

      // 4. Si aún faltan productos, completar con productos populares
      if (products.length < maxProducts) {
        try {
          const response = await catalogAPI.getProductos({
            limit: maxProducts * 2, // Obtener más para tener opciones
            solo_disponibles: true,
            orden: 'fecha',
            direccion: 'desc'
          });

          // Agregar productos que no estén ya incluidos
          const additionalProducts = response.productos.filter(p =>
            p.id.toString() !== currentProductId &&
            !products.some(existing => existing.id === p.id)
          );

          products = [...products, ...additionalProducts].slice(0, maxProducts);
        } catch (err) {
          console.warn('Error loading additional products:', err);
        }
      }

      relatedProducts = products;

    } catch (err) {
      console.error('Error loading related products:', err);
      error = err instanceof Error ? err.message : 'Error al cargar productos relacionados';
    } finally {
      loading = false;
    }
  }

  // Función para aleatorizar productos (opcional)
  function shuffleArray<T>(array: T[]): T[] {
    const shuffled = [...array];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }

  // Cargar productos al montar
  onMount(() => {
    loadRelatedProducts();
  });

  // Recargar si cambian las props principales
  $: if (currentProductId || categoryId || typeId) {
    loadRelatedProducts();
  }
</script>

<section class="py-8">
  <div class="flex items-center justify-between mb-6">
    <h2 class="text-2xl font-bold text-surface-900">
      {title}
    </h2>

    {#if relatedProducts.length > 0}
      <p class="text-sm text-surface-600">
        {relatedProducts.length} producto{relatedProducts.length !== 1 ? 's' : ''} encontrado{relatedProducts.length !== 1 ? 's' : ''}
      </p>
    {/if}
  </div>

  {#if loading}
    <!-- Estado de carga -->
    <div class="text-center py-8">
      <LoadingSpinner size="md" />
      <p class="mt-2 text-surface-600">Cargando productos relacionados...</p>
    </div>

  {:else if error}
    <!-- Estado de error -->
    <div class="text-center py-8">
      <div class="text-surface-400 text-4xl mb-4">😔</div>
      <h3 class="text-surface-900 font-medium mb-2">Error al cargar productos</h3>
      <p class="text-surface-600 text-sm mb-4">{error}</p>
      <button
        class="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        on:click={loadRelatedProducts}
      >
        Intentar nuevamente
      </button>
    </div>

  {:else if relatedProducts.length === 0}
    <!-- Estado vacío -->
    <div class="text-center py-8">
      <div class="text-surface-400 text-4xl mb-4">🔍</div>
      <h3 class="text-surface-900 font-medium mb-2">No hay productos relacionados</h3>
      <p class="text-surface-600 text-sm">
        No encontramos productos similares en este momento
      </p>
    </div>

  {:else}
    <!-- Grid de productos relacionados -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 lg:gap-6">
      {#each relatedProducts as producto (producto.id)}
        <ProductCard
          id={producto.id.toString()}
          name={producto.nombre}
          description={producto.descripcion || ''}
          price={Math.round(producto.precio_unitario * 100)}
          originalPrice={null}
          image=""
          rating={4.0}
          reviewCount={0}
          inStock={producto.en_stock}
          stockCount={producto.stock_disponible}
          isNew={false}
          isFeatured={false}
          slug={`producto-${producto.id}`}
          brand={producto.marca || ''}
          category={producto.clase_categoria_id?.toString() || ''}
          codigo={producto.codigo}
          imagenes={producto.imagenes || []}
          size="md"
          showQuickView={true}
          showWishlist={true}
        />
      {/each}
    </div>

    <!-- Enlace para ver más productos -->
    {#if relatedProducts.length >= maxProducts}
      <div class="text-center mt-8">
        <a
          href="/productos{categoryId ? `?categoria=${categoryId}` : ''}"
          class="inline-flex items-center px-6 py-3 border border-primary-600 text-primary-600 font-medium rounded-lg hover:bg-primary-50 transition-colors"
        >
          Ver más productos similares
          <svg class="ml-2 w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
          </svg>
        </a>
      </div>
    {/if}
  {/if}
</section>

<style>
  /* Asegurar que el grid se vea bien en todas las pantallas */
  @media (max-width: 640px) {
    :global(.grid) {
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    }
  }
</style>