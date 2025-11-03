<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { wishlistStore, type WishlistItem } from '../../lib/stores/wishlist';
  import { cartStore } from '../../lib/stores/cart';
  import { formatPrice, formatDiscount } from '../../lib/utils/formatters';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  const dispatch = createEventDispatcher<{
    close: {};
    'item-added-to-cart': { id: string; name: string };
    'go-to-product': { slug: string };
  }>();

  export let isOpen: boolean = false;

  let wishlistItems: WishlistItem[] = [];
  let sortBy: 'newest' | 'oldest' | 'name' | 'price-low' | 'price-high' = 'newest';

  // Subscribe to wishlist store
  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  // Reactive computations
  $: itemCount = wishlistStore.getCount(wishlistItems);
  $: isEmpty = itemCount === 0;

  // Functions
  function removeFromWishlist(productId: string) {
    wishlistStore.removeItem(productId);
  }

  async function addToCart(item: WishlistItem) {
    try {
      const token = localStorage.getItem('clienteToken');

      // Agregar al carrito local
      cartStore.addItem({
        id: item.id,
        name: item.name,
        price: item.price,
        image: item.image
      }, 1);

      // Si está autenticado, sincronizar con backend
      if (token) {
        await cartStore.addToBackend(item.id, 1);
      }

      dispatch('item-added-to-cart', { id: item.id, name: item.name });
    } catch (error) {
      console.error('Error adding to cart:', error);
    }
  }

  function goToProduct(slug: string) {
    dispatch('go-to-product', { slug });
    isOpen = false;
  }

  function clearWishlist() {
    wishlistStore.clearAll();
  }

  function handleSortChange(event: Event) {
    const target = event.target as HTMLSelectElement;
    sortBy = target.value as typeof sortBy;
    wishlistStore.sortBy(sortBy);
  }

  function formatDate(date: Date): string {
    return new Intl.DateTimeFormat('es-GT', {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    }).format(date);
  }

  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      isOpen = false;
      dispatch('close');
    }
  }

  function handleClose() {
    isOpen = false;
    dispatch('close');
  }
</script>

<!-- Wishlist Sidebar -->
{#if isOpen}
  <div
    class="fixed inset-0 z-50 overflow-hidden"
    on:click={handleBackdropClick}
    role="dialog"
    aria-labelledby="wishlist-title"
    aria-modal="true"
  >
    <!-- Backdrop -->
    <div class="absolute inset-0 bg-black bg-opacity-50 transition-opacity"></div>

    <!-- Sidebar -->
    <div class="absolute right-0 top-0 h-full w-full max-w-md bg-white shadow-xl transform transition-transform">
      <!-- Header -->
      <div class="flex items-center justify-between p-4 border-b border-surface-200">
        <div class="flex items-center">
          <h2 id="wishlist-title" class="text-lg font-semibold text-surface-900">
            ❤️ Mi Lista de Deseos
          </h2>
          {#if itemCount > 0}
            <Badge variant="primary" size="sm" class="ml-2">{itemCount}</Badge>
          {/if}
        </div>
        <button
          type="button"
          class="p-2 text-surface-400 hover:text-surface-600 transition-colors"
          on:click={handleClose}
          aria-label="Cerrar lista de deseos"
        >
          <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <!-- Content -->
      <div class="flex-1 overflow-y-auto p-4">
        {#if isEmpty}
          <!-- Empty state -->
          <div class="flex flex-col items-center justify-center py-12 text-center">
            <div class="text-6xl mb-4">💔</div>
            <h3 class="text-lg font-semibold text-surface-900 mb-2">
              Tu lista de deseos está vacía
            </h3>
            <p class="text-surface-600 mb-6 max-w-xs">
              Agrega productos que te gusten para encontrarlos fácilmente más tarde.
            </p>
            <Button
              variant="primary"
              size="md"
              on:click={() => {
                isOpen = false;
                window.location.href = '/productos';
              }}
            >
              Explorar productos
            </Button>
          </div>
        {:else}
          <!-- Sort dropdown -->
          <div class="mb-4">
            <label for="wishlist-sort" class="block text-sm font-medium text-surface-700 mb-2">
              Ordenar por:
            </label>
            <select
              id="wishlist-sort"
              bind:value={sortBy}
              on:change={handleSortChange}
              class="w-full p-2 border border-surface-300 rounded-md text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
            >
              <option value="newest">Más recientes</option>
              <option value="oldest">Más antiguos</option>
              <option value="name">Nombre A-Z</option>
              <option value="price-low">Precio menor</option>
              <option value="price-high">Precio mayor</option>
            </select>
          </div>

          <!-- Wishlist items -->
          <div class="space-y-4">
            {#each wishlistItems as item (item.id)}
              <div class="bg-surface-50 rounded-lg p-4 border border-surface-200">
                <!-- Item header -->
                <div class="flex justify-between items-start mb-3">
                  <div class="flex-1">
                    <h3 class="font-semibold text-surface-900 text-sm line-clamp-2 cursor-pointer hover:text-primary-600 transition-colors"
                        on:click={() => goToProduct(item.slug)}>
                      {item.name}
                    </h3>
                    <div class="flex items-center text-xs text-surface-500 mt-1">
                      <span>{item.brand}</span>
                      <span class="mx-1">•</span>
                      <span>Agregado {formatDate(item.addedAt)}</span>
                    </div>
                  </div>
                  <button
                    type="button"
                    class="text-surface-400 hover:text-red-500 transition-colors ml-2"
                    on:click={() => removeFromWishlist(item.id)}
                    title="Remover de favoritos"
                  >
                    <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>

                <!-- Item content -->
                <div class="flex gap-3">
                  <!-- Image -->
                  <div class="flex-shrink-0">
                    <img
                      src={item.image}
                      alt={item.name}
                      class="w-16 h-16 object-cover rounded-md cursor-pointer"
                      on:click={() => goToProduct(item.slug)}
                      loading="lazy"
                    />
                  </div>

                  <!-- Details -->
                  <div class="flex-1 min-w-0">
                    <!-- Price -->
                    <div class="flex items-baseline mb-2">
                      <span class="font-bold text-primary-600">
                        {formatPrice(item.price)}
                      </span>
                      {#if item.originalPrice && item.originalPrice > item.price}
                        <span class="ml-2 text-sm text-surface-500 line-through">
                          {formatPrice(item.originalPrice)}
                        </span>
                      {/if}
                    </div>

                    <!-- Stock status -->
                    <div class="mb-3">
                      {#if item.inStock}
                        <Badge variant="success" size="sm">En stock</Badge>
                      {:else}
                        <Badge variant="error" size="sm">Agotado</Badge>
                      {/if}
                    </div>

                    <!-- Actions -->
                    <div class="flex gap-2">
                      <Button
                        variant={item.inStock ? 'primary' : 'outline'}
                        size="sm"
                        disabled={!item.inStock}
                        on:click={() => addToCart(item)}
                        class="flex-1 text-xs"
                      >
                        {item.inStock ? '🛒 Agregar' : 'Agotado'}
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        on:click={() => goToProduct(item.slug)}
                        class="text-xs"
                      >
                        Ver
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            {/each}
          </div>

          <!-- Footer actions -->
          <div class="mt-6 pt-4 border-t border-surface-200">
            <Button
              variant="outline"
              size="md"
              fullWidth
              on:click={clearWishlist}
              class="text-red-600 border-red-200 hover:bg-red-50"
            >
              🗑️ Limpiar lista de deseos
            </Button>
          </div>
        {/if}
      </div>
    </div>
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

<!-- Usage Example:
<script>
  import Wishlist from './Wishlist.svelte';

  let showWishlist = false;

  function handleWishlistClose() {
    showWishlist = false;
  }
</script>

<Wishlist
  bind:isOpen={showWishlist}
  on:close={handleWishlistClose}
  on:item-added-to-cart={handleItemAddedToCart}
  on:go-to-product={handleGoToProduct}
/>
-->