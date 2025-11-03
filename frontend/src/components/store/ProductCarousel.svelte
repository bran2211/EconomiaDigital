<script lang="ts">
  import ProductCard from './ProductCard.svelte';
  import Button from '../ui/Button.svelte';

  export let products: Array<{
    id: string;
    name: string;
    description: string;
    price: number;
    originalPrice?: number;
    image: string;
    rating: number;
    reviewCount: number;
    inStock: boolean;
    stockCount: number;
    isNew?: boolean;
    isFeatured?: boolean;
    slug: string;
    brand: string;
    category: string;
  }> = [];

  export let title: string = '';
  export let subtitle: string = '';
  export let showViewAll: boolean = true;
  export let viewAllHref: string = '/productos';
  export let autoplay: boolean = false;
  export let autoplayInterval: number = 5000;
  export let productSize: 'sm' | 'md' | 'lg' = 'md';
  export let showQuickView: boolean = true;
  export let showWishlist: boolean = true;
  export let loading: boolean = false;
  export let error: string | null = null;

  // Responsive configuration for product carousels
  const responsiveConfig = [
    {
      breakpoint: 1536, // 2xl
      settings: {
        slidesToShow: 5,
        slidesToScroll: 2
      }
    },
    {
      breakpoint: 1280, // xl
      settings: {
        slidesToShow: 4,
        slidesToScroll: 2
      }
    },
    {
      breakpoint: 1024, // lg
      settings: {
        slidesToShow: 3,
        slidesToScroll: 1
      }
    },
    {
      breakpoint: 768, // md
      settings: {
        slidesToShow: 2,
        slidesToScroll: 1
      }
    },
    {
      breakpoint: 640, // sm
      settings: {
        slidesToShow: 1,
        slidesToScroll: 1,
        showArrows: false
      }
    }
  ];
</script>

<section class="py-8">
  {#if loading}
    <!-- Loading State -->
    <div class="text-center py-12">
      <div class="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600 mb-4"></div>
      <p class="text-surface-600">Cargando productos...</p>
    </div>
  {:else if error}
    <!-- Error State -->
    <div class="text-center py-12 bg-red-50 rounded-lg">
      <div class="text-red-500 text-4xl mb-4">⚠️</div>
      <p class="text-red-600 font-medium">Error cargando productos</p>
      <p class="text-red-500 text-sm mt-1">{error}</p>
    </div>
  {:else if products.length === 0}
    <!-- Empty State -->
    <div class="text-center py-12">
      <div class="text-4xl mb-4">📦</div>
      <p class="text-surface-600 font-medium">No hay productos disponibles</p>
      <p class="text-surface-500 text-sm mt-1">Intenta de nuevo más tarde</p>
    </div>
  {:else}
    <!-- Header -->
    {#if title || subtitle || showViewAll}
      <div class="flex items-center justify-between mb-6">
        <div class="flex-1">
          {#if title}
            <h2 class="text-2xl lg:text-3xl font-bold text-surface-900 mb-2">
              {title}
            </h2>
          {/if}
          {#if subtitle}
            <p class="text-surface-600 text-lg">
              {subtitle}
            </p>
          {/if}
        </div>

        {#if showViewAll}
          <div class="flex-shrink-0 ml-6">
            <Button variant="outline" href={viewAllHref}>
              Ver todos
              <svg class="w-4 h-4 ml-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
              </svg>
            </Button>
          </div>
        {/if}
      </div>
    {/if}

    <!-- Grid estático de productos -->
    <div class="grid gap-6 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {#each products as item}
        <ProductCard
          id={item.id}
          name={item.name}
          description={item.description}
          price={item.price}
          originalPrice={item.originalPrice}
          image={item.image}
          imagenes={item.imagenes || []}
          codigo={item.codigo || ''}
          rating={item.rating}
          reviewCount={item.reviewCount}
          inStock={item.inStock}
          stockCount={item.stockCount}
          isNew={item.isNew}
          isFeatured={item.isFeatured}
          slug={item.slug}
          brand={item.brand}
          category={item.category}
          size={productSize}
          showQuickView={showQuickView}
          showWishlist={showWishlist}
        />
      {/each}
    </div>

    <!-- Contador de productos mostrados -->
    {#if products.length > 0}
      <div class="mt-6 text-center text-sm text-surface-500">
        Mostrando {products.length} productos
      </div>
    {/if}
  {/if}
</section>

<!-- Usage Examples:
Basic product carousel:
<ProductCarousel
  products={featuredProducts}
  title="Productos destacados"
  subtitle="Seleccionados especialmente para ti"
/>

Autoplay carousel for offers:
<ProductCarousel
  products={offerProducts}
  title="🔥 Ofertas del día"
  subtitle="Por tiempo limitado"
  autoplay={true}
  autoplayInterval={4000}
  viewAllHref="/ofertas"
/>

Compact carousel:
<ProductCarousel
  products={relatedProducts}
  title="Productos relacionados"
  productSize="sm"
  showViewAll={false}
  showQuickView={false}
/>
-->