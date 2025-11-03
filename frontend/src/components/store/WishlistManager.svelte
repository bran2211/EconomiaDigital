<script lang="ts">
  import { wishlistStore } from '../../lib/stores/wishlist';
  import Wishlist from './Wishlist.svelte';
  import WishlistButton from './WishlistButton.svelte';

  let showWishlist = false;
  let wishlistItems = [];

  // Subscribe to wishlist store
  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  function handleOpenWishlist() {
    showWishlist = true;
  }

  function handleCloseWishlist() {
    showWishlist = false;
  }

  function handleGoToProduct(event) {
    window.location.href = `/productos/${event.detail.slug}`;
  }
</script>

<!-- Wishlist Button (only shows when there are items) -->
<WishlistButton on:open={handleOpenWishlist} />

<!-- Wishlist Sidebar -->
<Wishlist
  bind:isOpen={showWishlist}
  on:close={handleCloseWishlist}
  on:go-to-product={handleGoToProduct}
/>

<!-- Usage Example:
Simply include this component and it will manage both the floating button and sidebar
<WishlistManager />
-->