<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { wishlistStore } from '../../lib/stores/wishlist';
  import Badge from '../ui/Badge.svelte';

  const dispatch = createEventDispatcher<{
    open: {};
  }>();

  let wishlistItems = [];

  // Subscribe to wishlist store
  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  $: itemCount = wishlistStore.getCount(wishlistItems);
  $: hasItems = itemCount > 0;

  function openWishlist() {
    dispatch('open');
  }
</script>

<!-- Floating Wishlist Button -->
{#if hasItems}
  <div class="fixed bottom-6 left-6 z-40">
    <button
      type="button"
      class="relative bg-white rounded-full shadow-lg border border-surface-200 p-4 hover:shadow-xl transition-all duration-300 hover:scale-105"
      on:click={openWishlist}
      title="Ver lista de deseos"
    >
      <!-- Heart Icon -->
      <svg
        class="w-6 h-6 text-red-500"
        fill="currentColor"
        viewBox="0 0 24 24"
      >
        <path d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
      </svg>

      <!-- Badge with count -->
      <div class="absolute -top-2 -right-2">
        <Badge variant="accent" size="sm">
          {itemCount}
        </Badge>
      </div>

      <!-- Pulse animation -->
      <div class="absolute inset-0 rounded-full bg-red-500 opacity-20 animate-ping"></div>
    </button>
  </div>
{/if}

<!-- Usage Example:
<script>
  import WishlistButton from './WishlistButton.svelte';
  import Wishlist from './Wishlist.svelte';

  let showWishlist = false;

  function handleOpenWishlist() {
    showWishlist = true;
  }
</script>

<WishlistButton on:open={handleOpenWishlist} />
<Wishlist bind:isOpen={showWishlist} />
-->