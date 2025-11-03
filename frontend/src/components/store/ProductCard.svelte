<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { cartStore } from '../../lib/stores/cart';
  import { formatPrice, formatDiscount } from '../../lib/utils/formatters';
  import Badge from '../ui/Badge.svelte';
  import Button from '../ui/Button.svelte';
  import { comparisonStore } from '../../lib/stores/comparison';
  import { wishlistStore } from '../../lib/stores/wishlist';
  import { notifications } from '../../lib/stores/notifications';
  import QuickView from './QuickView.svelte';

  const dispatch = createEventDispatcher();

  // Props del producto
  export let id: string;
  export let name: string;
  export let description = '';
  export let price: number; // Precio en centavos
  export let originalPrice: number | null = null; // Precio original si hay descuento
  export let image: string;
  export let images: string[] = [];
  export let rating = 0;
  export let reviewCount = 0;
  export let inStock = true;
  export let stockCount = 0;
  export let isNew = false;
  export let isFeatured = false;
  export let slug: string;
  export let brand = '';
  export let category = '';

  // Props adicionales para datos de la API
  export let codigo = '';
  export let imagenes: any[] = []; // Array de ProductoImagen de la API

  // Props de diseño
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let showQuickView = true;
  export let showWishlist = false;
  export let showComparison = true;

  // Estados internos
  let isLoading = false;
  let imageLoaded = false;
  let imageError = false;
  let comparedProducts = [];
  let wishlistItems = [];
  let quickViewOpen = false;

  // Subscribe to stores
  comparisonStore.subscribe(products => {
    comparedProducts = products;
  });

  wishlistStore.subscribe(items => {
    wishlistItems = items;
  });

  // Calcular descuento si hay precio original
  $: hasDiscount = originalPrice && originalPrice > price;
  $: discountText = hasDiscount ? formatDiscount(originalPrice, price) : '';

  // Determinar badge principal
  $: primaryBadge = !inStock ? 'out-of-stock' :
                   hasDiscount ? 'sale' :
                   isNew ? 'new' :
                   isFeatured ? 'featured' : null;

  // Funciones para manejar imágenes de la API
  function getImageUrl(): string {
    // 1. Buscar imagen primaria en el array de imagenes de la API
    if (imagenes && imagenes.length > 0) {
      // Buscar imagen principal (is_primary o es_principal)
      const imagenPrimaria = imagenes.find(img => img.is_primary || img.es_principal);
      if (imagenPrimaria && imagenPrimaria.url) {
        return imagenPrimaria.url;
      }
      // Si no hay primaria, usar la primera disponible
      if (imagenes[0] && imagenes[0].url) {
        return imagenes[0].url;
      }
    }

    // 2. Usar el prop image si está disponible
    if (image && image.trim() !== '') {
      return image;
    }

    // 3. Fallback a placeholder de Unsplash
    return 'https://images.unsplash.com/photo-1441986300917-64674bd600d8?w=400&h=400&fit=crop&q=80';
  }

  function getAltText(): string {
    // Buscar alt_text en imagenes de la API
    if (imagenes && imagenes.length > 0) {
      const imagenPrimaria = imagenes.find(img => img.is_primary);
      if (imagenPrimaria && imagenPrimaria.alt_text) {
        return imagenPrimaria.alt_text;
      }
      if (imagenes[0] && imagenes[0].alt_text) {
        return imagenes[0].alt_text;
      }
    }

    return name || 'Producto';
  }

  function getAllImages(): string[] {
    // Combinar imágenes de la API con el prop images
    let todasImagenes: string[] = [];

    // Agregar imágenes de la API
    if (imagenes && imagenes.length > 0) {
      todasImagenes = imagenes
        .filter(img => img.url && img.url.trim() !== '')
        .map(img => img.url);
    }

    // Agregar imágenes del prop (para compatibilidad)
    if (images && images.length > 0) {
      todasImagenes = [...todasImagenes, ...images];
    }

    // Si no hay imágenes, usar el prop image
    if (todasImagenes.length === 0 && image && image.trim() !== '') {
      todasImagenes = [image];
    }

    return todasImagenes;
  }

  // Variables reactivas para imágenes
  $: imagenPrincipal = getImageUrl();
  $: textoAlt = getAltText();
  $: todasLasImagenes = getAllImages();

  // Configuración de tamaños
  const sizes = {
    sm: {
      card: 'w-full max-w-xs',
      image: 'h-32',
      title: 'text-sm',
      price: 'text-base'
    },
    md: {
      card: 'w-full',
      image: 'h-40 sm:h-48',
      title: 'text-sm sm:text-base',
      price: 'text-lg'
    },
    lg: {
      card: 'w-full max-w-md',
      image: 'h-48 sm:h-56',
      title: 'text-base sm:text-lg',
      price: 'text-xl'
    }
  };

  // Funciones
  async function addToCart() {
    if (!inStock || isLoading) return;

    isLoading = true;

    try {
      // Verificar si el usuario está autenticado
      const token = localStorage.getItem('clienteToken');

      if (token) {
        // Usuario autenticado: agregar tanto al frontend como al backend
        // 1. Agregar al carrito local para feedback inmediato
        cartStore.addItem({
          id,
          name,
          price,
          image: imagenPrincipal
        }, 1);

        // 2. Agregar al backend (sin sincronización automática)
        const success = await cartStore.addToBackend(id, 1);

        if (success) {
          // Notificación de éxito
          notifications.success(`✅ ${name} agregado al carrito`, 3000);
          dispatch('added-to-cart', { id, name });
        } else {
          // Si falló el backend, remover del carrito local
          cartStore.removeItem(id);
          throw new Error('Error al agregar al backend');
        }
      } else {
        // Usuario no autenticado: agregar solo al localStorage
        cartStore.addItem({
          id,
          name,
          price,
          image: imagenPrincipal
        }, 1);

        // Notificación de éxito
        notifications.success(`✅ ${name} agregado al carrito`, 3000);
        dispatch('added-to-cart', { id, name });
      }
    } catch (error) {
      console.error('Error adding to cart:', error);

      // Notificación de error
      notifications.error('Error al agregar el producto al carrito. Inténtalo nuevamente.', 5000);

      dispatch('error', { message: 'Error al agregar al carrito' });
    } finally {
      isLoading = false;
    }
  }

  function goToProduct() {
    window.location.href = `/productos/producto-${id}`;
  }

  function handleImageLoad() {
    imageLoaded = true;
  }

  function handleImageError() {
    imageError = true;
    console.warn(`Error loading image for product ${name} (ID: ${id})`);
  }

  function handleQuickView() {
    quickViewOpen = true;
    dispatch('quick-view', { id, name, slug });
  }

  function handleWishlist() {
    const wishlistItem = {
      id,
      name,
      price,
      originalPrice,
      image: imagenPrincipal,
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

    dispatch('toggle-wishlist', { id, name, inWishlist: !wasInWishlist });
  }

  // Generar estrellas para rating
  function generateStars(rating: number) {
    const stars = [];
    const fullStars = Math.floor(rating);
    const hasHalfStar = rating % 1 >= 0.5;

    for (let i = 0; i < 5; i++) {
      if (i < fullStars) {
        stars.push('full');
      } else if (i === fullStars && hasHalfStar) {
        stars.push('half');
      } else {
        stars.push('empty');
      }
    }
    return stars;
  }

  $: stars = generateStars(rating);

  // Check if product is in comparison and wishlist
  $: isInComparison = comparisonStore.isInComparison(id, comparedProducts);
  $: isInWishlist = wishlistStore.isInWishlist(id, wishlistItems);

  // Create product object for QuickView
  $: quickViewProduct = {
    id,
    name,
    description,
    price,
    originalPrice,
    image: imagenPrincipal,
    images: todasLasImagenes,
    rating,
    reviewCount,
    inStock,
    stockCount,
    isNew,
    isFeatured,
    slug,
    brand,
    category,
    codigo
  };

  // Add to comparison function
  function addToComparison() {
    const product = {
      id,
      name,
      description,
      price,
      originalPrice,
      image: imagenPrincipal,
      rating,
      reviewCount,
      inStock,
      stockCount,
      isNew,
      isFeatured,
      slug,
      brand,
      category
    };

    try {
      comparisonStore.addProduct(product);
      notifications.success(`⚖️ ${name} agregado a comparación`, 2000);
      dispatch('added-to-comparison', { id, name });
    } catch (error) {
      // La tienda puede devolver error si ya hay muchos productos en comparación
      notifications.warning('No puedes comparar más de 4 productos al mismo tiempo', 3000);
    }
  }

  function removeFromComparison() {
    comparisonStore.removeProduct(id);
    notifications.info(`❌ ${name} removido de comparación`, 2000);
    dispatch('removed-from-comparison', { id, name });
  }
</script>

<div class="group bg-white rounded-lg shadow-sm border border-surface-200 hover:shadow-md transition-all duration-300 overflow-hidden {sizes[size].card} relative">

  <!-- Badge principal -->
  {#if primaryBadge}
    <div class="absolute top-3 left-3 z-10">
      {#if primaryBadge === 'sale' && discountText}
        <Badge variant="warning" size="sm">{discountText}</Badge>
      {:else if primaryBadge === 'new'}
        <Badge variant="success" size="sm">Nuevo</Badge>
      {:else if primaryBadge === 'featured'}
        <Badge variant="accent" size="sm">Destacado</Badge>
      {:else if primaryBadge === 'out-of-stock'}
        <Badge variant="error" size="sm">Agotado</Badge>
      {/if}
    </div>
  {/if}

  <!-- Wishlist button -->
  {#if showWishlist}
    <button
      type="button"
      class="absolute top-3 right-3 z-10 p-2 bg-white/80 hover:bg-white rounded-full shadow-sm transition-colors"
      on:click|stopPropagation={handleWishlist}
      aria-label={isInWishlist ? 'Remover de favoritos' : 'Agregar a favoritos'}
    >
      <svg
        class="w-4 h-4 transition-colors {isInWishlist ? 'text-red-500 fill-current' : 'text-surface-600 hover:text-red-500'}"
        fill={isInWishlist ? 'currentColor' : 'none'}
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
      </svg>
    </button>
  {/if}

  <!-- Imagen del producto -->
  <div class="relative {sizes[size].image} cursor-pointer group/image" on:click={goToProduct}>
    <img
      src={imagenPrincipal}
      alt={textoAlt}
      class="w-full h-full object-contain"
    />

    <!-- Quick View overlay (aparece al hacer hover en la imagen) -->
    {#if showQuickView}
      <div class="absolute inset-0 bg-black/20 opacity-0 group-hover/image:opacity-100 transition-opacity duration-200 flex items-center justify-center">
        <button
          type="button"
          class="bg-white text-surface-900 px-4 py-2 rounded-lg font-medium shadow-lg hover:bg-surface-50 transition-colors transform scale-90 group-hover/image:scale-100 transition-transform duration-200"
          on:click|stopPropagation={handleQuickView}
          aria-label="Vista rápida de {name}"
        >
          👀 Vista rápida
        </button>
      </div>
    {/if}
  </div>

  <!-- Contenido de la tarjeta -->
  <div class="p-4">
    <!-- Marca y código -->
    <div class="mb-1 space-y-1">
      {#if brand}
        <div class="text-xs text-surface-500 uppercase tracking-wide">
          {brand}
        </div>
      {/if}
      {#if codigo}
        <div class="text-xs text-surface-400 font-mono">
          #{codigo}
        </div>
      {/if}
    </div>

    <!-- Nombre del producto -->
    <h3 class="font-semibold text-surface-900 mb-2 {sizes[size].title} line-clamp-2 cursor-pointer hover:text-primary-600 transition-colors"
        on:click={goToProduct}>
      {name}
    </h3>

    <!-- Rating y reviews -->
    {#if rating > 0}
      <div class="flex items-center mb-3">
        <div class="flex items-center mr-2">
          {#each stars as star}
            <svg class="w-4 h-4 {star === 'full' ? 'text-accent-500' : star === 'half' ? 'text-accent-300' : 'text-surface-300'}"
                 fill="currentColor" viewBox="0 0 20 20">
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
          {/each}
        </div>
        {#if reviewCount > 0}
          <span class="text-xs text-surface-500">({reviewCount})</span>
        {/if}
      </div>
    {/if}

    <!-- Precio -->
    <div class="flex items-baseline mb-4">
      <span class="font-bold text-primary-600 {sizes[size].price}">
        {formatPrice(price)}
      </span>
      {#if hasDiscount}
        <span class="ml-2 text-sm text-surface-500 line-through">
          {formatPrice(originalPrice)}
        </span>
      {/if}
    </div>

    <!-- Stock info (opcional) -->
    {#if stockCount > 0 && stockCount <= 5}
      <div class="text-xs text-warning-600 mb-3">
        Solo {stockCount} disponibles
      </div>
    {/if}

    <!-- Botones de acción -->
    <div class="flex gap-2">
      <!-- Botón agregar al carrito -->
      <Button
        variant={inStock ? 'primary' : 'outline'}
        size="md"
        fullWidth={!showComparison && !showQuickView}
        disabled={!inStock}
        loading={isLoading}
        on:click={addToCart}
        class={showComparison || showQuickView ? 'flex-1' : ''}
      >
        {#if !inStock}
          Agotado
        {:else if isLoading}
          Agregando...
        {:else}
          🛒 Agregar
        {/if}
      </Button>

      <!-- Botón Quick View -->
      {#if showQuickView}
        <Button
          variant="outline"
          size="md"
          on:click={handleQuickView}
          class="px-3"
          title="Vista rápida de {name}"
        >
          👀
        </Button>
      {/if}

      <!-- Botón de comparación -->
      {#if showComparison && inStock}
        <Button
          variant={isInComparison ? 'accent' : 'outline'}
          size="md"
          on:click={isInComparison ? removeFromComparison : addToComparison}
          class="px-3"
          title={isInComparison ? 'Remover de comparación' : 'Agregar a comparación'}
        >
          {#if isInComparison}
            ✓
          {:else}
            ⚖️
          {/if}
        </Button>
      {/if}
    </div>
  </div>
</div>

<!-- QuickView Modal -->
<QuickView
  bind:isOpen={quickViewOpen}
  product={quickViewProduct}
  on:close={() => quickViewOpen = false}
  on:added-to-cart={(e) => dispatch('added-to-cart', e.detail)}
  on:go-to-product={(e) => window.location.href = `/productos/${e.detail.slug}`}
/>

<style>
  .line-clamp-2 {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
</style>