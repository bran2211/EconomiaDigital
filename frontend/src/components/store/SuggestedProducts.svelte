<script lang="ts">
  import { onMount } from 'svelte';
  import { catalogAPI, type ProductoCatalogo } from '../../lib/api/catalog';
  import { wishlistStore } from '../../lib/stores/wishlist';
  import { cartStore } from '../../lib/stores/cart';
  import ProductCard from './ProductCard.svelte';
  import LoadingSpinner from '../LoadingSpinner.svelte';

  // Props
  export let maxProducts: number = 6;
  export let title: string = 'Sugeridos para ti';
  export let subtitle: string = 'Basado en tus productos favoritos y carrito';

  // Estados
  let suggestedProducts: ProductoCatalogo[] = [];
  let loading = true;
  let error = '';

  // Stores locales
  let wishlistItems: any[] = [];
  let cartItems: any[] = [];

  // Subscribe to stores
  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  cartStore.subscribe(store => {
    cartItems = store.items || [];
  });

  // Función para obtener categorías de interés del usuario
  function getUserInterestCategories(): { categories: number[], brands: string[], searchTerms: string[] } {
    const categories = new Set<number>();
    const brands = new Set<string>();
    const searchTerms = new Set<string>();

    // Analizar wishlist
    wishlistItems.forEach(item => {
      if (item.category && !isNaN(parseInt(item.category))) {
        categories.add(parseInt(item.category));
      }
      if (item.brand) {
        brands.add(item.brand.toLowerCase());
      }
    });

    // Analizar carrito
    cartItems.forEach(item => {
      if (item.category && !isNaN(parseInt(item.category))) {
        categories.add(parseInt(item.category));
      }
      if (item.brand) {
        brands.add(item.brand.toLowerCase());
      }
    });

    // Analizar historial de búsqueda (localStorage)
    if (typeof window !== 'undefined') {
      try {
        const searchHistory = localStorage.getItem('comprafacil-search-history');
        if (searchHistory) {
          const searches = JSON.parse(searchHistory);
          searches.slice(0, 5).forEach((term: string) => {
            searchTerms.add(term.toLowerCase());
          });
        }
      } catch (err) {
        console.warn('Error reading search history:', err);
      }
    }

    return {
      categories: Array.from(categories),
      brands: Array.from(brands),
      searchTerms: Array.from(searchTerms)
    };
  }

  // Función para obtener IDs de productos ya vistos/comprados
  function getExcludedProductIds(): string[] {
    const excluded = new Set<string>();

    // Excluir productos en wishlist
    wishlistItems.forEach(item => excluded.add(item.id));

    // Excluir productos en carrito
    cartItems.forEach(item => excluded.add(item.id));

    // Excluir productos recientemente vistos
    if (typeof window !== 'undefined') {
      try {
        const viewedProducts = localStorage.getItem('comprafacil-viewed-products');
        if (viewedProducts) {
          const viewed = JSON.parse(viewedProducts);
          viewed.slice(0, 10).forEach((id: string) => excluded.add(id));
        }
      } catch (err) {
        console.warn('Error reading viewed products:', err);
      }
    }

    return Array.from(excluded);
  }

  // Función para cargar productos sugeridos
  async function loadSuggestedProducts() {
    loading = true;
    error = '';

    try {
      const userInterests = getUserInterestCategories();
      const excludedIds = getExcludedProductIds();
      let allSuggestions: ProductoCatalogo[] = [];

      // Estrategia 1: Productos de categorías de interés
      if (userInterests.categories.length > 0) {
        for (const categoryId of userInterests.categories.slice(0, 3)) {
          try {
            const response = await catalogAPI.getProductosPorCategoria(categoryId, {
              limit: 4,
              solo_disponibles: true,
              orden: 'fecha',
              direccion: 'desc'
            });

            const filteredProducts = response.productos.filter(p =>
              !excludedIds.includes(p.id.toString())
            );

            allSuggestions = [...allSuggestions, ...filteredProducts];
          } catch (err) {
            console.warn(`Error loading products for category ${categoryId}:`, err);
          }
        }
      }

      // Estrategia 2: Productos de marcas favoritas
      if (userInterests.brands.length > 0) {
        for (const brand of userInterests.brands.slice(0, 2)) {
          try {
            const response = await catalogAPI.getProductos({
              search: brand,
              limit: 3,
              solo_disponibles: true,
              orden: 'fecha',
              direccion: 'desc'
            });

            const brandProducts = response.productos.filter(p =>
              p.marca &&
              p.marca.toLowerCase().includes(brand) &&
              !excludedIds.includes(p.id.toString()) &&
              !allSuggestions.some(existing => existing.id === p.id)
            );

            allSuggestions = [...allSuggestions, ...brandProducts];
          } catch (err) {
            console.warn(`Error loading products for brand ${brand}:`, err);
          }
        }
      }

      // Estrategia 3: Productos basados en términos de búsqueda
      if (userInterests.searchTerms.length > 0) {
        for (const term of userInterests.searchTerms.slice(0, 2)) {
          try {
            const response = await catalogAPI.buscarProductos(term, 3);

            const searchProducts = response.resultados
              .filter(p => !excludedIds.includes(p.id.toString()))
              .map(p => ({
                id: p.id,
                codigo: p.codigo,
                nombre: p.nombre,
                descripcion: '',
                precio_unitario: p.precio_unitario,
                stock_disponible: p.stock_disponible,
                en_stock: p.stock_disponible > 0,
                is_status: true,
                clase_categoria_id: undefined,
                tipo_categoria_id: undefined,
                marca: '',
                modelo: '',
                imagenes: p.imagen_principal ? [{ url: p.imagen_principal, is_primary: true }] : [],
                created_at: undefined,
                updated_at: undefined
              })) as ProductoCatalogo[];

            const uniqueSearchProducts = searchProducts.filter(p =>
              !allSuggestions.some(existing => existing.id === p.id)
            );

            allSuggestions = [...allSuggestions, ...uniqueSearchProducts];
          } catch (err) {
            console.warn(`Error searching products for term ${term}:`, err);
          }
        }
      }

      // Estrategia 4: Si no hay suficientes sugerencias, agregar productos populares
      if (allSuggestions.length < maxProducts) {
        try {
          const response = await catalogAPI.getProductos({
            limit: maxProducts * 2,
            solo_disponibles: true,
            orden: 'fecha',
            direccion: 'desc'
          });

          const popularProducts = response.productos.filter(p =>
            !excludedIds.includes(p.id.toString()) &&
            !allSuggestions.some(existing => existing.id === p.id)
          );

          allSuggestions = [...allSuggestions, ...popularProducts];
        } catch (err) {
          console.warn('Error loading popular products:', err);
        }
      }

      // Aleatorizar y limitar resultados
      const shuffled = shuffleArray(allSuggestions);
      suggestedProducts = shuffled.slice(0, maxProducts);

      // Guardar productos sugeridos en el historial (para mejorar futuras sugerencias)
      if (typeof window !== 'undefined' && suggestedProducts.length > 0) {
        try {
          const suggestedIds = suggestedProducts.map(p => p.id.toString());
          localStorage.setItem('comprafacil-suggested-history', JSON.stringify(suggestedIds));
        } catch (err) {
          console.warn('Error saving suggested history:', err);
        }
      }

    } catch (err) {
      console.error('Error loading suggested products:', err);
      error = err instanceof Error ? err.message : 'Error al cargar productos sugeridos';

      // Fallback: cargar productos populares básicos
      try {
        const response = await catalogAPI.getProductos({
          limit: maxProducts,
          solo_disponibles: true,
          orden: 'fecha',
          direccion: 'desc'
        });
        suggestedProducts = response.productos;
      } catch (fallbackErr) {
        console.error('Fallback also failed:', fallbackErr);
      }
    } finally {
      loading = false;
    }
  }

  // Función para aleatorizar array
  function shuffleArray<T>(array: T[]): T[] {
    const shuffled = [...array];
    for (let i = shuffled.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
    }
    return shuffled;
  }

  // Función para guardar término de búsqueda
  export function saveSearchTerm(term: string) {
    if (typeof window === 'undefined' || !term || term.trim().length < 2) return;

    try {
      const searchHistory = localStorage.getItem('comprafacil-search-history');
      let history: string[] = searchHistory ? JSON.parse(searchHistory) : [];

      // Remover término si ya existe y agregarlo al inicio
      history = history.filter(h => h.toLowerCase() !== term.toLowerCase());
      history.unshift(term.trim());

      // Mantener solo los últimos 10 términos
      history = history.slice(0, 10);

      localStorage.setItem('comprafacil-search-history', JSON.stringify(history));
    } catch (err) {
      console.warn('Error saving search term:', err);
    }
  }

  // Función para marcar producto como visto
  export function markProductAsViewed(productId: string) {
    if (typeof window === 'undefined' || !productId) return;

    try {
      const viewedProducts = localStorage.getItem('comprafacil-viewed-products');
      let viewed: string[] = viewedProducts ? JSON.parse(viewedProducts) : [];

      // Remover si ya existe y agregarlo al inicio
      viewed = viewed.filter(id => id !== productId);
      viewed.unshift(productId);

      // Mantener solo los últimos 20 productos vistos
      viewed = viewed.slice(0, 20);

      localStorage.setItem('comprafacil-viewed-products', JSON.stringify(viewed));
    } catch (err) {
      console.warn('Error saving viewed product:', err);
    }
  }

  // Cargar productos al montar
  onMount(() => {
    // Delay pequeño para asegurar que los stores estén cargados
    setTimeout(loadSuggestedProducts, 100);
  });

  // Recargar cuando cambien los stores importantes
  $: if (wishlistItems.length >= 0 || cartItems.length >= 0) {
    // Solo recargar si hay suficiente información del usuario
    if (wishlistItems.length > 0 || cartItems.length > 0) {
      setTimeout(loadSuggestedProducts, 100);
    }
  }

  // Determinar si mostrar el componente
  $: shouldShow = suggestedProducts.length > 0 || loading;
</script>

{#if shouldShow}
  <section class="py-8 bg-gradient-to-r from-surface-50 to-primary-50/30 rounded-xl">
    <div class="px-6">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-2xl font-bold text-surface-900">
            {title}
          </h2>
          <p class="text-surface-600 text-sm mt-1">
            {subtitle}
          </p>
        </div>

        {#if suggestedProducts.length > 0}
          <button
            class="text-sm text-primary-600 hover:text-primary-700 font-medium"
            on:click={loadSuggestedProducts}
            disabled={loading}
          >
            🔄 Actualizar
          </button>
        {/if}
      </div>

      {#if loading}
        <!-- Estado de carga -->
        <div class="text-center py-8">
          <LoadingSpinner size="md" />
          <p class="mt-2 text-surface-600">Personalizando sugerencias...</p>
        </div>

      {:else if error}
        <!-- Estado de error -->
        <div class="text-center py-8">
          <div class="text-surface-400 text-4xl mb-4">🤖</div>
          <h3 class="text-surface-900 font-medium mb-2">Error al personalizar</h3>
          <p class="text-surface-600 text-sm mb-4">{error}</p>
          <button
            class="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
            on:click={loadSuggestedProducts}
          >
            Intentar nuevamente
          </button>
        </div>

      {:else if suggestedProducts.length === 0}
        <!-- Estado vacío -->
        <div class="text-center py-8">
          <div class="text-surface-400 text-4xl mb-4">🎯</div>
          <h3 class="text-surface-900 font-medium mb-2">Personaliza tus sugerencias</h3>
          <p class="text-surface-600 text-sm">
            Agrega productos a favoritos o al carrito para recibir mejores recomendaciones
          </p>
        </div>

      {:else}
        <!-- Grid de productos sugeridos -->
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-3 gap-4 lg:gap-6">
          {#each suggestedProducts as producto (producto.id)}
            <div class="bg-white rounded-lg border border-surface-200 overflow-hidden hover:shadow-md transition-shadow">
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
                on:added-to-cart={() => {
                  // Recargar sugerencias después de agregar al carrito
                  setTimeout(loadSuggestedProducts, 500);
                }}
                on:toggle-wishlist={() => {
                  // Recargar sugerencias después de cambiar wishlist
                  setTimeout(loadSuggestedProducts, 500);
                }}
              />
            </div>
          {/each}
        </div>

        <!-- Información de personalización -->
        <div class="mt-6 text-center">
          <p class="text-xs text-surface-500">
            💡 Sugerencias basadas en tu actividad reciente
          </p>
        </div>
      {/if}
    </div>
  </section>
{/if}

<style>
  /* Mejorar el diseño del grid en pantallas pequeñas */
  @media (max-width: 640px) {
    :global(.grid) {
      grid-template-columns: 1fr;
    }
  }

  @media (min-width: 641px) and (max-width: 1024px) {
    :global(.grid) {
      grid-template-columns: repeat(2, 1fr);
    }
  }
</style>