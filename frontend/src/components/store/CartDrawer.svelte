<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { cartStore } from '../../lib/stores/cart';
  import { formatPrice } from '../../lib/utils/formatters';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  const dispatch = createEventDispatcher();

  export let isOpen = false;

  // Estados internos
  let isUpdating = false;
  let drawerElement: HTMLElement;

  // Configuración
  const shippingThreshold = 15000; // Q150.00 en centavos
  const shippingCost = 2500; // Q25.00 en centavos

  // Calculados reactivos
  $: subtotal = $cartStore.total;
  $: isEligibleForFreeShipping = subtotal >= shippingThreshold;
  $: shipping = isEligibleForFreeShipping ? 0 : shippingCost;
  $: total = subtotal + shipping;
  $: remainingForFreeShipping = shippingThreshold - subtotal;

  // Funciones del carrito
  async function updateQuantity(productId: string, variant: any, newQuantity: number) {
    if (isUpdating) return;

    isUpdating = true;
    try {
      if (newQuantity <= 0) {
        // Eliminar del frontend
        cartStore.removeItem(productId, variant);
        // Eliminar del backend también
        await cartStore.removeFromBackend(productId);
      } else {
        // Actualizar en frontend
        cartStore.updateQuantity(productId, variant, newQuantity);
        // Actualizar en backend también
        await cartStore.updateBackendQuantity(productId, newQuantity);
      }
    } catch (error) {
      console.error('Error updating quantity:', error);
    } finally {
      isUpdating = false;
    }
  }

  async function removeItem(productId: string, variant: any) {
    try {
      // Eliminar del frontend
      cartStore.removeItem(productId, variant);
      // Eliminar del backend también
      await cartStore.removeFromBackend(productId);
    } catch (error) {
      console.error('Error removing item:', error);
    }
  }

  async function clearCart() {
    await cartStore.clearBackend();
  }

  function closeDrawer() {
    isOpen = false;
    dispatch('close');
  }

  function goToCheckout() {
    window.location.href = '/verificar-pedido';
  }

  function continueShopping() {
    closeDrawer();
    window.location.href = '/productos';
  }

  function goToProduct(slug: string) {
    window.location.href = `/productos/${slug}`;
  }

  // Manejar escape key
  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && isOpen) {
      closeDrawer();
    }
  }

  // Manejar click fuera del drawer
  function handleBackdropClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      closeDrawer();
    }
  }

  // Prevenir scroll del body cuando está abierto
  $: if (typeof window !== 'undefined') {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
  }

  onMount(() => {
    // Limpiar al desmontar
    return () => {
      if (typeof window !== 'undefined') {
        document.body.style.overflow = 'unset';
      }
    };
  });
</script>

<svelte:window on:keydown={handleKeydown} />

<!-- Overlay y drawer -->
{#if isOpen}
  <div
    class="fixed inset-0 z-50 overflow-hidden"
    aria-labelledby="slide-over-title"
    role="dialog"
    aria-modal="true"
  >
    <!-- Backdrop -->
    <div class="absolute inset-0 overflow-hidden">
      <div
        class="absolute inset-0 bg-black bg-opacity-50 transition-opacity duration-300"
        on:click={handleBackdropClick}
        aria-hidden="true"
      ></div>

      <!-- Drawer -->
      <div class="fixed inset-y-0 right-0 pl-4 max-w-full flex sm:pl-6 lg:pl-8">
        <div
          bind:this={drawerElement}
          class="w-screen max-w-md transform transition-transform duration-300 ease-in-out {isOpen ? 'translate-x-0' : 'translate-x-full'}"
        >
          <div class="h-full flex flex-col bg-white shadow-xl">

            <!-- Header -->
            <div class="flex items-center justify-between p-4 border-b border-surface-200">
              <h2 class="text-lg font-semibold text-surface-900" id="slide-over-title">
                Tu carrito ({$cartStore.itemCount})
              </h2>
              <button
                type="button"
                class="text-surface-400 hover:text-surface-500 focus:outline-none focus:text-surface-500 transition-colors p-2"
                on:click={closeDrawer}
                aria-label="Cerrar carrito"
              >
                <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <!-- Content -->
            <div class="flex-1 flex flex-col">
              {#if $cartStore.items.length === 0}
                <!-- Empty cart state -->
                <div class="flex-1 flex flex-col items-center justify-center p-6 text-center">
                  <div class="w-16 h-16 bg-surface-100 rounded-full flex items-center justify-center mb-4">
                    <svg class="w-8 h-8 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                    </svg>
                  </div>
                  <h3 class="text-lg font-medium text-surface-900 mb-2">
                    Tu carrito está vacío
                  </h3>
                  <p class="text-surface-500 mb-6">
                    Agrega algunos productos para comenzar tu compra
                  </p>
                  <Button
                    variant="primary"
                    size="md"
                    on:click={continueShopping}
                  >
                    Explorar productos
                  </Button>
                </div>
              {:else}
                <!-- Cart items -->
                <div class="flex-1 overflow-y-auto p-4 space-y-4">
                  {#each $cartStore.items as item (item.id + JSON.stringify(item.variant))}
                    <div class="flex items-start space-x-3 p-3 bg-surface-50 rounded-lg">
                      <!-- Product image -->
                      <div class="flex-shrink-0">
                        <button
                          type="button"
                          class="w-16 h-16 bg-surface-200 rounded-lg overflow-hidden focus:outline-none focus:ring-2 focus:ring-primary-500"
                          on:click={() => goToProduct(item.slug || '')}
                        >
                          {#if item.image}
                            <img
                              src={item.image}
                              alt={item.name}
                              class="w-full h-full object-cover"
                              loading="lazy"
                            />
                          {:else}
                            <div class="w-full h-full flex items-center justify-center">
                              <svg class="w-6 h-6 text-surface-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                              </svg>
                            </div>
                          {/if}
                        </button>
                      </div>

                      <!-- Product info -->
                      <div class="flex-1 min-w-0">
                        <h4 class="text-sm font-medium text-surface-900 mb-1 line-clamp-2">
                          <button
                            type="button"
                            class="text-left hover:text-primary-600 transition-colors focus:outline-none focus:text-primary-600"
                            on:click={() => goToProduct(item.slug || '')}
                          >
                            {item.name}
                          </button>
                        </h4>

                        <!-- Variant info -->
                        {#if item.variant && (item.variant.size || item.variant.color)}
                          <div class="flex flex-wrap gap-1 mb-2">
                            {#if item.variant.size}
                              <Badge variant="neutral" size="sm">Talla: {item.variant.size}</Badge>
                            {/if}
                            {#if item.variant.color}
                              <Badge variant="neutral" size="sm">Color: {item.variant.color}</Badge>
                            {/if}
                          </div>
                        {/if}

                        <!-- Price and quantity controls -->
                        <div class="flex items-center justify-between">
                          <div class="text-sm font-semibold text-primary-600">
                            {formatPrice(item.price)}
                          </div>

                          <!-- Quantity controls -->
                          <div class="flex items-center space-x-2">
                            <button
                              type="button"
                              class="w-8 h-8 rounded-full border border-surface-300 flex items-center justify-center text-surface-600 hover:bg-surface-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                              disabled={isUpdating || item.quantity <= 1}
                              on:click={() => updateQuantity(item.id, item.variant, item.quantity - 1)}
                            >
                              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 12H4" />
                              </svg>
                            </button>

                            <span class="text-sm font-medium min-w-[2rem] text-center">
                              {item.quantity}
                            </span>

                            <button
                              type="button"
                              class="w-8 h-8 rounded-full border border-surface-300 flex items-center justify-center text-surface-600 hover:bg-surface-100 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                              disabled={isUpdating}
                              on:click={() => updateQuantity(item.id, item.variant, item.quantity + 1)}
                            >
                              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                              </svg>
                            </button>
                          </div>
                        </div>

                        <!-- Remove button -->
                        <div class="mt-2">
                          <button
                            type="button"
                            class="text-xs text-error-600 hover:text-error-700 transition-colors"
                            on:click={() => removeItem(item.id, item.variant)}
                          >
                            Eliminar
                          </button>
                        </div>
                      </div>
                    </div>
                  {/each}

                  <!-- Free shipping progress -->
                  {#if !isEligibleForFreeShipping && subtotal > 0}
                    <div class="bg-accent-50 border border-accent-200 rounded-lg p-3">
                      <div class="flex items-center text-accent-800 text-sm mb-2">
                        <svg class="w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
                        </svg>
                        Te faltan {formatPrice(remainingForFreeShipping)} para envío gratis
                      </div>
                      <div class="w-full bg-accent-200 rounded-full h-2">
                        <div
                          class="bg-accent-500 h-2 rounded-full transition-all duration-300"
                          style="width: {Math.min((subtotal / shippingThreshold) * 100, 100)}%"
                        ></div>
                      </div>
                    </div>
                  {/if}
                </div>

                <!-- Footer with totals and checkout -->
                <div class="border-t border-surface-200 p-4 space-y-4">
                  <!-- Clear cart button -->
                  {#if $cartStore.items.length > 1}
                    <button
                      type="button"
                      class="text-sm text-surface-500 hover:text-error-600 transition-colors"
                      on:click={clearCart}
                    >
                      Vaciar carrito
                    </button>
                  {/if}

                  <!-- Totals -->
                  <div class="space-y-2">
                    <div class="flex justify-between text-sm">
                      <span class="text-surface-600">Subtotal</span>
                      <span class="font-medium">{formatPrice(subtotal)}</span>
                    </div>
                    <div class="flex justify-between text-sm">
                      <span class="text-surface-600">Envío</span>
                      <span class="font-medium">
                        {#if isEligibleForFreeShipping}
                          <span class="text-success-600">Gratis</span>
                        {:else}
                          {formatPrice(shipping)}
                        {/if}
                      </span>
                    </div>
                    <div class="border-t border-surface-200 pt-2">
                      <div class="flex justify-between">
                        <span class="text-base font-semibold">Total</span>
                        <span class="text-lg font-bold text-primary-600">{formatPrice(total)}</span>
                      </div>
                    </div>
                  </div>

                  <!-- Action buttons -->
                  <div class="space-y-3">
                    <Button
                      variant="primary"
                      size="lg"
                      fullWidth={true}
                      on:click={goToCheckout}
                    >
                      Verificar pedido
                    </Button>
                    <Button
                      variant="outline"
                      size="md"
                      fullWidth={true}
                      on:click={continueShopping}
                    >
                      Seguir comprando
                    </Button>
                  </div>
                </div>
              {/if}
            </div>
          </div>
        </div>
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