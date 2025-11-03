<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { cartStore } from '../../lib/stores/cart';
  import { formatPrice, formatDiscount } from '../../lib/utils/formatters';
  import { comparisonStore } from '../../lib/stores/comparison';
  import Modal from '../ui/Modal.svelte';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  const dispatch = createEventDispatcher<{
    close: {};
    'added-to-cart': { id: string; name: string };
    'added-to-comparison': { id: string; name: string };
    'go-to-product': { slug: string };
  }>();

  export let isOpen: boolean = false;
  export let product: {
    id: string;
    name: string;
    description: string;
    price: number;
    originalPrice?: number;
    image: string;
    images?: string[];
    rating: number;
    reviewCount: number;
    inStock: boolean;
    stockCount: number;
    isNew: boolean;
    isFeatured?: boolean;
    slug: string;
    brand: string;
    category: string;
    specifications?: Array<{ label: string; value: string }>;
    features?: string[];
  } | null = null;

  let selectedImageIndex = 0;
  let isAddingToCart = false;
  let comparedProducts = [];

  // Subscribe to comparison store
  comparisonStore.subscribe(products => {
    comparedProducts = products;
  });

  // Reactive computations
  $: hasDiscount = product?.originalPrice && product.originalPrice > product.price;
  $: discountText = hasDiscount ? formatDiscount(product.originalPrice, product.price) : '';
  $: isInComparison = product ? comparisonStore.isInComparison(product.id, comparedProducts) : false;
  $: allImages = product ? [product.image, ...(product.images || [])] : [];
  $: primaryBadge = !product?.inStock ? 'out-of-stock' :
                   hasDiscount ? 'sale' :
                   product?.isNew ? 'new' :
                   product?.isFeatured ? 'featured' : null;

  // Functions
  async function addToCart() {
    if (!product || !product.inStock || isAddingToCart) return;

    isAddingToCart = true;

    try {
      // Verificar si el usuario está autenticado
      const token = localStorage.getItem('clienteToken');

      if (token) {
        // Usuario autenticado: agregar tanto al frontend como al backend
        // 1. Agregar al carrito local para feedback inmediato
        cartStore.addItem({
          id: product.id,
          name: product.name,
          price: product.price,
          image: product.image
        }, 1);

        // 2. Agregar al backend (sin sincronización automática)
        const success = await cartStore.addToBackend(product.id, 1);

        if (success) {
          dispatch('added-to-cart', { id: product.id, name: product.name });
        } else {
          // Si falló el backend, remover del carrito local
          cartStore.removeItem(product.id);
          throw new Error('Error al agregar al backend');
        }
      } else {
        // Usuario no autenticado: agregar solo al localStorage
        cartStore.addItem({
          id: product.id,
          name: product.name,
          price: product.price,
          image: product.image
        }, 1);

        dispatch('added-to-cart', { id: product.id, name: product.name });
      }
    } catch (error) {
      console.error('Error adding to cart:', error);
    } finally {
      isAddingToCart = false;
    }
  }

  function addToComparison() {
    if (!product) return;

    comparisonStore.addProduct(product);
    dispatch('added-to-comparison', { id: product.id, name: product.name });
  }

  function removeFromComparison() {
    if (!product) return;

    comparisonStore.removeProduct(product.id);
  }

  function goToProductPage() {
    if (product) {
      dispatch('go-to-product', { slug: product.slug });
      isOpen = false;
    }
  }

  function selectImage(index: number) {
    selectedImageIndex = index;
  }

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

  $: stars = product ? generateStars(product.rating) : [];

  // Close modal when product is null
  $: if (!product) {
    isOpen = false;
  }

  function handleClose() {
    isOpen = false;
    dispatch('close');
  }
</script>

{#if product}
  <Modal
    bind:isOpen
    title="Vista rápida"
    size="xl"
    closeOnBackdrop={true}
    on:close={handleClose}
  >
    <div class="grid md:grid-cols-2 gap-8">
      <!-- Product Images -->
      <div class="space-y-4">
        <!-- Main Image -->
        <div class="aspect-square bg-surface-100 rounded-lg overflow-hidden">
          <img
            src={allImages[selectedImageIndex]}
            alt={product.name}
            class="w-full h-full object-cover"
            loading="lazy"
          />
        </div>

        <!-- Image Thumbnails -->
        {#if allImages.length > 1}
          <div class="flex gap-2 overflow-x-auto pb-2">
            {#each allImages as image, index}
              <button
                type="button"
                class="flex-shrink-0 w-16 h-16 bg-surface-100 rounded-md overflow-hidden border-2 transition-colors"
                class:border-primary-500={selectedImageIndex === index}
                class:border-surface-200={selectedImageIndex !== index}
                on:click={() => selectImage(index)}
              >
                <img
                  src={image}
                  alt="{product.name} - imagen {index + 1}"
                  class="w-full h-full object-cover"
                  loading="lazy"
                />
              </button>
            {/each}
          </div>
        {/if}
      </div>

      <!-- Product Info -->
      <div class="space-y-6">
        <!-- Header -->
        <div>
          <!-- Badges -->
          {#if primaryBadge}
            <div class="mb-3">
              {#if primaryBadge === 'sale' && discountText}
                <Badge variant="warning" size="md">{discountText}</Badge>
              {:else if primaryBadge === 'new'}
                <Badge variant="success" size="md">Nuevo</Badge>
              {:else if primaryBadge === 'featured'}
                <Badge variant="accent" size="md">Destacado</Badge>
              {:else if primaryBadge === 'out-of-stock'}
                <Badge variant="error" size="md">Agotado</Badge>
              {/if}
            </div>
          {/if}

          <!-- Brand -->
          {#if product.brand}
            <div class="text-sm text-surface-500 mb-2 uppercase tracking-wide">
              {product.brand}
            </div>
          {/if}

          <!-- Title -->
          <h2 class="text-2xl font-bold text-surface-900 mb-3">
            {product.name}
          </h2>

          <!-- Rating -->
          {#if product.rating > 0}
            <div class="flex items-center mb-4">
              <div class="flex items-center mr-3">
                {#each stars as star}
                  <svg class="w-5 h-5 {star === 'full' ? 'text-accent-500' : star === 'half' ? 'text-accent-300' : 'text-surface-300'}"
                       fill="currentColor" viewBox="0 0 20 20">
                    <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                  </svg>
                {/each}
              </div>
              <span class="text-lg font-semibold text-surface-900 mr-1">{product.rating}</span>
              <span class="text-surface-500">({product.reviewCount} reseñas)</span>
            </div>
          {/if}
        </div>

        <!-- Price -->
        <div class="border-b border-surface-200 pb-6">
          <div class="flex items-baseline mb-2">
            <span class="text-3xl font-bold text-primary-600">
              {formatPrice(product.price)}
            </span>
            {#if hasDiscount}
              <span class="ml-3 text-lg text-surface-500 line-through">
                {formatPrice(product.originalPrice)}
              </span>
            {/if}
          </div>

          {#if product.stockCount > 0 && product.stockCount <= 5}
            <div class="text-sm text-warning-600">
              ⚠️ Solo {product.stockCount} disponibles
            </div>
          {/if}
        </div>

        <!-- Description -->
        {#if product.description}
          <div>
            <h3 class="font-semibold text-surface-900 mb-2">Descripción</h3>
            <p class="text-surface-600 leading-relaxed">
              {product.description}
            </p>
          </div>
        {/if}

        <!-- Features -->
        {#if product.features && product.features.length > 0}
          <div>
            <h3 class="font-semibold text-surface-900 mb-3">Características destacadas</h3>
            <ul class="space-y-2">
              {#each product.features as feature}
                <li class="flex items-start">
                  <svg class="w-5 h-5 text-success-500 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                    <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
                  </svg>
                  <span class="text-surface-600">{feature}</span>
                </li>
              {/each}
            </ul>
          </div>
        {/if}

        <!-- Specifications -->
        {#if product.specifications && product.specifications.length > 0}
          <div>
            <h3 class="font-semibold text-surface-900 mb-3">Especificaciones</h3>
            <div class="space-y-2">
              {#each product.specifications as spec}
                <div class="flex justify-between py-1">
                  <span class="text-surface-600">{spec.label}:</span>
                  <span class="font-medium text-surface-900">{spec.value}</span>
                </div>
              {/each}
            </div>
          </div>
        {/if}

        <!-- Actions -->
        <div class="space-y-3 pt-4 border-t border-surface-200">
          <!-- Add to cart -->
          <Button
            variant={product.inStock ? 'primary' : 'outline'}
            size="lg"
            fullWidth
            disabled={!product.inStock}
            loading={isAddingToCart}
            on:click={addToCart}
          >
            {#if !product.inStock}
              🚫 Producto agotado
            {:else if isAddingToCart}
              Agregando al carrito...
            {:else}
              🛒 Agregar al carrito
            {/if}
          </Button>

          <!-- Secondary actions -->
          <div class="flex gap-3">
            <!-- View full product -->
            <Button
              variant="outline"
              size="md"
              fullWidth
              on:click={goToProductPage}
            >
              👁️ Ver producto completo
            </Button>

            <!-- Add to comparison -->
            {#if product.inStock}
              <Button
                variant={isInComparison ? 'accent' : 'outline'}
                size="md"
                on:click={isInComparison ? removeFromComparison : addToComparison}
                title={isInComparison ? 'Remover de comparación' : 'Agregar a comparación'}
              >
                {#if isInComparison}
                  ✓ En comparación
                {:else}
                  ⚖️ Comparar
                {/if}
              </Button>
            {/if}
          </div>
        </div>
      </div>
    </div>
  </Modal>
{/if}

<!-- Usage Example:
<script>
  import QuickView from './QuickView.svelte';

  let showQuickView = false;
  let selectedProduct = null;

  function handleQuickView(event) {
    selectedProduct = event.detail.product;
    showQuickView = true;
  }

  function handleQuickViewClose() {
    showQuickView = false;
    selectedProduct = null;
  }
</script>

<QuickView
  bind:isOpen={showQuickView}
  product={selectedProduct}
  on:close={handleQuickViewClose}
  on:added-to-cart={handleAddedToCart}
  on:go-to-product={handleGoToProduct}
/>
-->