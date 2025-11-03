<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { comparisonStore } from '../../lib/stores/comparison';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';
  import Modal from '../ui/Modal.svelte';
  import Card from '../ui/Card.svelte';

  export let maxProducts: number = 4;
  export let showFloatingButton: boolean = true;

  const dispatch = createEventDispatcher<{
    compare: { products: any[] };
    remove: { productId: string };
    clear: {};
  }>();

  let showModal = false;
  let comparedProducts = [];

  // Subscribe to store changes
  comparisonStore.subscribe(products => {
    comparedProducts = products;
  });

  // Add product to comparison
  export function addToComparison(product: any) {
    comparisonStore.addProduct(product);
    dispatch('compare', { products: comparedProducts });
  }

  // Remove product from comparison
  export function removeFromComparison(productId: string) {
    comparisonStore.removeProduct(productId);
    dispatch('remove', { productId });
  }

  // Clear all comparisons
  export function clearComparison() {
    comparisonStore.clearAll();
    dispatch('clear');
  }

  // Check if product is in comparison
  export function isInComparison(productId: string): boolean {
    return comparisonStore.isInComparison(productId, comparedProducts);
  }

  // Open comparison modal
  function openComparison() {
    if (comparedProducts.length > 1) {
      showModal = true;
    }
  }

  // Format price
  function formatPrice(price: number): string {
    return `Q${(price / 100).toLocaleString('es-GT', { minimumFractionDigits: 2 })}`;
  }

  // Get rating stars
  function getRatingStars(rating: number): string {
    return '★'.repeat(Math.floor(rating)) + '☆'.repeat(5 - Math.floor(rating));
  }

  // Compare specifications
  function getSpecs(product: any) {
    return [
      { label: 'Marca', value: product.brand },
      { label: 'Categoría', value: product.category },
      { label: 'Calificación', value: `${product.rating}/5 (${product.reviewCount} reseñas)` },
      { label: 'Stock', value: product.inStock ? `${product.stockCount} disponibles` : 'Agotado' },
      { label: 'Estado', value: product.isNew ? 'Nuevo' : 'Disponible' }
    ];
  }

  // Determine best value for each spec
  function getBestValues(products: any[]) {
    return {
      lowestPrice: Math.min(...products.map(p => p.price)),
      highestRating: Math.max(...products.map(p => p.rating)),
      mostReviews: Math.max(...products.map(p => p.reviewCount)),
      mostStock: Math.max(...products.filter(p => p.inStock).map(p => p.stockCount))
    };
  }

  $: bestValues = getBestValues(comparedProducts);
</script>

<!-- Floating Comparison Button -->
{#if showFloatingButton && comparedProducts.length > 0}
  <div class="fixed bottom-6 right-6 z-50">
    <div class="bg-white rounded-lg shadow-lg border border-surface-200 p-3 max-w-sm">
      <div class="flex items-center justify-between mb-3">
        <h3 class="font-semibold text-surface-900 text-sm">
          Comparar productos ({comparedProducts.length})
        </h3>
        <button
          on:click={clearComparison}
          class="text-surface-400 hover:text-surface-600 text-xs"
          title="Limpiar comparación"
        >
          ✕
        </button>
      </div>

      <!-- Product thumbnails -->
      <div class="flex -space-x-2 mb-3">
        {#each comparedProducts.slice(0, 3) as product}
          <div class="w-8 h-8 rounded-full overflow-hidden border-2 border-white bg-surface-100">
            <img
              src={product.image}
              alt={product.name}
              class="w-full h-full object-cover"
            />
          </div>
        {/each}
        {#if comparedProducts.length > 3}
          <div class="w-8 h-8 rounded-full border-2 border-white bg-surface-200 flex items-center justify-center text-xs font-semibold text-surface-600">
            +{comparedProducts.length - 3}
          </div>
        {/if}
      </div>

      <!-- Actions -->
      <div class="flex space-x-2">
        <Button
          variant="primary"
          size="sm"
          fullWidth
          disabled={comparedProducts.length < 2}
          on:click={openComparison}
        >
          Comparar
        </Button>
        <Button variant="outline" size="sm" on:click={clearComparison}>
          Limpiar
        </Button>
      </div>
    </div>
  </div>
{/if}

<!-- Comparison Modal -->
<Modal
  bind:isOpen={showModal}
  title="Comparar productos"
  size="xl"
  closeOnBackdrop={true}
>
  <div class="max-h-96 overflow-y-auto">
    {#if comparedProducts.length > 1}
      <!-- Products Header -->
      <div class="grid grid-cols-1 gap-4 mb-6" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
        <!-- Empty cell for labels -->
        <div></div>

        <!-- Product cards -->
        {#each comparedProducts as product}
          <Card padding="sm" class="text-center">
            <div class="relative">
              <button
                on:click={() => removeFromComparison(product.id)}
                class="absolute -top-2 -right-2 w-6 h-6 bg-red-100 hover:bg-red-200 text-red-600 rounded-full flex items-center justify-center text-xs transition-colors"
                title="Remover de comparación"
              >
                ✕
              </button>

              <img
                src={product.image}
                alt={product.name}
                class="w-full h-24 object-cover rounded-lg mb-3"
              />

              <h3 class="font-semibold text-sm text-surface-900 mb-2 line-clamp-2">
                {product.name}
              </h3>

              <!-- Price -->
              <div class="mb-2">
                <div class="text-lg font-bold text-primary-600"
                     class:text-green-600={product.price === bestValues.lowestPrice}>
                  {formatPrice(product.price)}
                </div>
                {#if product.originalPrice}
                  <div class="text-sm text-surface-500 line-through">
                    {formatPrice(product.originalPrice)}
                  </div>
                {/if}
              </div>

              <!-- Badges -->
              <div class="flex flex-wrap gap-1 justify-center">
                {#if product.price === bestValues.lowestPrice}
                  <Badge variant="accent" size="sm">Mejor precio</Badge>
                {/if}
                {#if product.rating === bestValues.highestRating}
                  <Badge variant="primary" size="sm">Mejor valorado</Badge>
                {/if}
                {#if product.isNew}
                  <Badge variant="outline" size="sm">Nuevo</Badge>
                {/if}
              </div>
            </div>
          </Card>
        {/each}
      </div>

      <!-- Comparison Table -->
      <div class="space-y-1 text-sm">
        <!-- Price comparison -->
        <div class="grid grid-cols-1 gap-4 py-2 border-b border-surface-200" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Precio</div>
          {#each comparedProducts as product}
            <div class="text-center font-semibold"
                 class:text-green-600={product.price === bestValues.lowestPrice}>
              {formatPrice(product.price)}
              {#if product.originalPrice}
                <div class="text-xs text-surface-500 line-through">
                  {formatPrice(product.originalPrice)}
                </div>
              {/if}
            </div>
          {/each}
        </div>

        <!-- Rating comparison -->
        <div class="grid grid-cols-1 gap-4 py-2 border-b border-surface-200" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Calificación</div>
          {#each comparedProducts as product}
            <div class="text-center"
                 class:text-green-600={product.rating === bestValues.highestRating}>
              <div class="text-yellow-400 text-xs">{getRatingStars(product.rating)}</div>
              <div class="font-semibold">{product.rating}/5</div>
              <div class="text-xs text-surface-500">({product.reviewCount} reseñas)</div>
            </div>
          {/each}
        </div>

        <!-- Brand comparison -->
        <div class="grid grid-cols-1 gap-4 py-2 border-b border-surface-200" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Marca</div>
          {#each comparedProducts as product}
            <div class="text-center">{product.brand}</div>
          {/each}
        </div>

        <!-- Category comparison -->
        <div class="grid grid-cols-1 gap-4 py-2 border-b border-surface-200" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Categoría</div>
          {#each comparedProducts as product}
            <div class="text-center capitalize">{product.category}</div>
          {/each}
        </div>

        <!-- Stock comparison -->
        <div class="grid grid-cols-1 gap-4 py-2 border-b border-surface-200" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Disponibilidad</div>
          {#each comparedProducts as product}
            <div class="text-center">
              {#if product.inStock}
                <Badge variant="accent" size="sm">En stock</Badge>
                <div class="text-xs text-surface-500 mt-1">
                  {product.stockCount} disponibles
                </div>
              {:else}
                <Badge variant="outline" size="sm">Agotado</Badge>
              {/if}
            </div>
          {/each}
        </div>

        <!-- Description comparison -->
        <div class="grid grid-cols-1 gap-4 py-2" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
          <div class="font-semibold text-surface-900">Descripción</div>
          {#each comparedProducts as product}
            <div class="text-center text-xs text-surface-600">
              {product.description}
            </div>
          {/each}
        </div>
      </div>

      <!-- Actions -->
      <div class="mt-6 grid grid-cols-1 gap-4" style="grid-template-columns: 200px repeat({comparedProducts.length}, 1fr);">
        <div></div>
        {#each comparedProducts as product}
          <div class="flex flex-col space-y-2">
            <Button variant="primary" size="sm" fullWidth href="/productos/{product.slug}">
              Ver detalles
            </Button>
            <Button variant="outline" size="sm" fullWidth>
              Agregar al carrito
            </Button>
          </div>
        {/each}
      </div>

    {:else}
      <div class="text-center py-8">
        <div class="text-4xl mb-4">📊</div>
        <h3 class="text-lg font-semibold text-surface-900 mb-2">
          Agrega productos para comparar
        </h3>
        <p class="text-surface-600">
          Necesitas al menos 2 productos para hacer una comparación.
        </p>
      </div>
    {/if}
  </div>

  <div slot="footer" class="flex justify-between">
    <Button variant="outline" on:click={clearComparison}>
      Limpiar comparación
    </Button>
    <Button variant="primary" on:click={() => showModal = false}>
      Cerrar
    </Button>
  </div>
</Modal>

<style>
  .line-clamp-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
</style>

<!-- Usage Example:
<script>
  import ProductComparison from './ProductComparison.svelte';
  import { comparisonStore } from '../../lib/stores/comparison';

  let comparison;

  function handleAddToComparison(product) {
    comparison.addToComparison(product);
  }

  function handleRemoveFromComparison(productId) {
    comparison.removeFromComparison(productId);
  }
</script>

<ProductComparison bind:this={comparison} />

<!-- In ProductCard component -->
<!--
<Button
  variant="outline"
  size="sm"
  on:click={() => handleAddToComparison(product)}
  disabled={comparisonStore.isInComparison(product.id, comparedProducts)}
>
  {comparisonStore.isInComparison(product.id, comparedProducts) ? 'En comparación' : 'Comparar'}
</Button>
-->