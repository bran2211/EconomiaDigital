<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { wishlistStore } from '../../lib/stores/wishlist';
  import { notifications } from '../../lib/stores/notifications';

  const dispatch = createEventDispatcher();

  // Props del producto
  export let id: string;
  export let name: string;
  export let price: number;
  export let originalPrice: number | null = null;
  export let image: string;
  export let slug: string;
  export let brand = '';
  export let category = '';
  export let rating = 0;
  export let inStock = true;

  // Props de diseño
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let variant: 'icon' | 'button' | 'link' = 'icon';
  export let showText = true;

  // Estados internos
  let wishlistItems: any[] = [];
  let isToggling = false;

  // Subscribe to wishlist store
  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  // Configuración de tamaños
  const sizeConfig = {
    sm: {
      icon: 'w-4 h-4',
      button: 'px-2 py-1 text-xs',
      text: 'text-xs'
    },
    md: {
      icon: 'w-5 h-5',
      button: 'px-3 py-2 text-sm',
      text: 'text-sm'
    },
    lg: {
      icon: 'w-6 h-6',
      button: 'px-4 py-2 text-base',
      text: 'text-base'
    }
  };

  // Verificar si está en wishlist
  $: isInWishlist = wishlistStore.isInWishlist(id, wishlistItems);

  // Función para toggle wishlist
  async function handleToggleWishlist() {
    if (isToggling) return;

    isToggling = true;

    try {
      const wishlistItem = {
        id,
        name,
        price,
        originalPrice,
        image,
        slug,
        brand,
        category,
        rating,
        inStock
      };

      const wasInWishlist = isInWishlist;
      wishlistStore.toggleItem(wishlistItem);

      // Notificación según la acción
      if (wasInWishlist) {
        notifications.info(`💔 ${name} removido de favoritos`, 2000);
      } else {
        notifications.success(`💖 ${name} agregado a favoritos`, 2000);
      }

      dispatch('toggle', {
        productId: id,
        productName: name,
        isInWishlist: !wasInWishlist
      });

    } catch (error) {
      notifications.error('Error al actualizar favoritos', 3000);
    } finally {
      isToggling = false;
    }
  }

  // Textos dinámicos
  $: buttonText = isInWishlist ? 'En favoritos' : 'Agregar a favoritos';
  $: ariaLabel = isInWishlist ? `Remover ${name} de favoritos` : `Agregar ${name} a favoritos`;
</script>

{#if variant === 'icon'}
  <!-- Variante icono (para ProductCard) -->
  <button
    type="button"
    class="p-2 bg-white/80 hover:bg-white rounded-full shadow-sm transition-all duration-200 group disabled:opacity-50 disabled:cursor-not-allowed"
    class:bg-red-50={isInWishlist}
    class:border-red-200={isInWishlist}
    on:click|stopPropagation={handleToggleWishlist}
    disabled={isToggling}
    aria-label={ariaLabel}
    title={ariaLabel}
  >
    <svg
      class="{sizeConfig[size].icon} transition-all duration-200"
      class:text-red-500={isInWishlist}
      class:fill-current={isInWishlist}
      class:text-surface-600={!isInWishlist}
      class:group-hover:text-red-500={!isInWishlist}
      class:group-hover:scale-110={!isToggling}
      fill={isInWishlist ? 'currentColor' : 'none'}
      viewBox="0 0 24 24"
      stroke="currentColor"
      stroke-width="2"
    >
      <path stroke-linecap="round" stroke-linejoin="round" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
    </svg>

    {#if isToggling}
      <div class="absolute inset-0 flex items-center justify-center">
        <div class="w-3 h-3 border-2 border-surface-400 border-t-transparent rounded-full animate-spin"></div>
      </div>
    {/if}
  </button>

{:else if variant === 'button'}
  <!-- Variante botón completo -->
  <button
    type="button"
    class="{sizeConfig[size].button} font-medium rounded-lg transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
    class:bg-red-100={isInWishlist}
    class:text-red-700={isInWishlist}
    class:border-red-200={isInWishlist}
    class:border={isInWishlist}
    class:bg-surface-100={!isInWishlist}
    class:text-surface-700={!isInWishlist}
    class:hover:bg-red-50={!isInWishlist}
    class:hover:text-red-600={!isInWishlist}
    on:click={handleToggleWishlist}
    disabled={isToggling}
    aria-label={ariaLabel}
  >
    <div class="flex items-center space-x-2">
      <svg
        class="{sizeConfig[size].icon}"
        class:text-red-500={isInWishlist}
        class:fill-current={isInWishlist}
        fill={isInWishlist ? 'currentColor' : 'none'}
        viewBox="0 0 24 24"
        stroke="currentColor"
        stroke-width="2"
      >
        <path stroke-linecap="round" stroke-linejoin="round" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
      </svg>

      {#if showText}
        <span class={sizeConfig[size].text}>
          {#if isToggling}
            Actualizando...
          {:else}
            {buttonText}
          {/if}
        </span>
      {/if}
    </div>
  </button>

{:else if variant === 'link'}
  <!-- Variante enlace de texto -->
  <button
    type="button"
    class="{sizeConfig[size].text} font-medium transition-colors duration-200 disabled:opacity-50 disabled:cursor-not-allowed"
    class:text-red-600={isInWishlist}
    class:text-surface-600={!isInWishlist}
    class:hover:text-red-600={!isInWishlist}
    on:click={handleToggleWishlist}
    disabled={isToggling}
    aria-label={ariaLabel}
  >
    <div class="flex items-center space-x-1">
      <svg
        class="{sizeConfig[size].icon}"
        class:text-red-500={isInWishlist}
        class:fill-current={isInWishlist}
        fill={isInWishlist ? 'currentColor' : 'none'}
        viewBox="0 0 24 24"
        stroke="currentColor"
        stroke-width="2"
      >
        <path stroke-linecap="round" stroke-linejoin="round" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
      </svg>

      {#if showText}
        <span>
          {#if isToggling}
            Actualizando...
          {:else}
            {buttonText}
          {/if}
        </span>
      {/if}
    </div>
  </button>
{/if}

<style>
  .animate-spin {
    animation: spin 1s linear infinite;
  }

  @keyframes spin {
    from {
      transform: rotate(0deg);
    }
    to {
      transform: rotate(360deg);
    }
  }
</style>