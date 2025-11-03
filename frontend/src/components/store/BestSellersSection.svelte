<script lang="ts">
  import ProductCard from './ProductCard.svelte';
  import Button from '../ui/Button.svelte';
  import Badge from '../ui/Badge.svelte';

  export let title = 'Más vendidos';
  export let subtitle = 'Los productos favoritos de nuestros clientes';
  export let products = [];
  export let maxProducts = 8;
  export let showRanking = true;

  function goToProducts() {
    window.location.href = '/productos';
  }

  // Agregar ranking a los productos
  $: rankedProducts = products
    .slice(0, maxProducts)
    .map((product, index) => ({
      ...product,
      rank: index + 1
    }));
</script>

<section class="py-12 lg:py-16 bg-white">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

    <!-- Header -->
    <div class="text-center mb-8 lg:mb-12">
      <div class="flex items-center justify-center mb-4">
        <span class="text-4xl mr-3">🏆</span>
        <h2 class="text-3xl lg:text-4xl font-bold text-surface-900">
          {title}
        </h2>
      </div>

      <p class="text-lg text-surface-600 mb-6 max-w-2xl mx-auto">
        {subtitle}
      </p>

      <!-- Stats -->
      <div class="flex justify-center items-center space-x-8 text-sm text-surface-500">
        <div class="flex items-center">
          <svg class="w-5 h-5 text-success-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
            <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
          </svg>
          Más de 10,000 vendidos
        </div>
        <div class="flex items-center">
          <svg class="w-5 h-5 text-accent-500 mr-2" fill="currentColor" viewBox="0 0 20 20">
            <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
          </svg>
          4.8 promedio de calificación
        </div>
      </div>
    </div>

    {#if rankedProducts.length > 0}
      <!-- Top 3 Featured -->
      <div class="mb-12">
        <h3 class="text-xl font-semibold text-surface-900 mb-6 text-center">
          🥇 Top 3 más vendidos
        </h3>

        <div class="grid lg:grid-cols-3 gap-6 mb-8">
          {#each rankedProducts.slice(0, 3) as product, index}
            <div class="relative">
              <!-- Ranking badge -->
              {#if showRanking}
                <div class="absolute -top-3 -left-3 z-20">
                  <div class="w-12 h-12 rounded-full flex items-center justify-center text-white font-bold text-lg shadow-lg
                    {index === 0 ? 'bg-gradient-to-br from-yellow-400 to-yellow-600' :
                     index === 1 ? 'bg-gradient-to-br from-gray-300 to-gray-500' :
                     'bg-gradient-to-br from-orange-400 to-orange-600'}">
                    {product.rank}
                  </div>
                </div>
              {/if}

              <!-- Crown for #1 -->
              {#if index === 0}
                <div class="absolute -top-6 left-1/2 transform -translate-x-1/2 z-20">
                  <span class="text-2xl">👑</span>
                </div>
              {/if}

              <ProductCard
                id={product.id}
                name={product.name}
                description={product.description}
                price={product.price}
                originalPrice={product.originalPrice}
                image={product.image}
                rating={product.rating}
                reviewCount={product.reviewCount}
                inStock={product.inStock}
                stockCount={product.stockCount}
                isNew={product.isNew}
                isFeatured={true}
                slug={product.slug}
                brand={product.brand}
                category={product.category}
                size="lg"
                showQuickView={true}
                showWishlist={true}
              />
            </div>
          {/each}
        </div>
      </div>

      <!-- Resto de productos -->
      {#if rankedProducts.length > 3}
        <div class="mb-8">
          <h3 class="text-lg font-semibold text-surface-900 mb-6">
            También populares
          </h3>

          <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-4 lg:gap-6">
            {#each rankedProducts.slice(3) as product}
              <div class="relative">
                <!-- Ranking badge pequeño -->
                {#if showRanking}
                  <div class="absolute -top-2 -left-2 z-20">
                    <Badge variant="neutral" size="sm">#{product.rank}</Badge>
                  </div>
                {/if}

                <ProductCard
                  id={product.id}
                  name={product.name}
                  description={product.description}
                  price={product.price}
                  originalPrice={product.originalPrice}
                  image={product.image}
                  rating={product.rating}
                  reviewCount={product.reviewCount}
                  inStock={product.inStock}
                  stockCount={product.stockCount}
                  isNew={product.isNew}
                  isFeatured={product.isFeatured}
                  slug={product.slug}
                  brand={product.brand}
                  category={product.category}
                  size="md"
                  showQuickView={true}
                  showWishlist={false}
                />
              </div>
            {/each}
          </div>
        </div>
      {/if}

      <!-- Ver más productos -->
      <div class="text-center">
        <Button
          variant="primary"
          size="lg"
          on:click={goToProducts}
        >
          Ver todos los productos
          <svg class="w-5 h-5 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 8l4 4m0 0l-4 4m4-4H3" />
          </svg>
        </Button>
      </div>
    {:else}
      <!-- Estado vacío -->
      <div class="text-center py-12">
        <div class="text-6xl mb-4">📊</div>
        <h3 class="text-xl font-semibold text-surface-900 mb-2">
          ¡Pronto mostraremos nuestros más vendidos!
        </h3>
        <p class="text-surface-600 mb-6">
          Estamos recopilando data de ventas para mostrarte los productos favoritos.
        </p>
        <Button
          variant="outline"
          size="md"
          on:click={goToProducts}
        >
          Explorar catálogo
        </Button>
      </div>
    {/if}

    <!-- Why these are popular -->
    <div class="mt-16 bg-surface-50 rounded-xl p-6 lg:p-8">
      <div class="text-center mb-8">
        <h3 class="text-xl font-semibold text-surface-900 mb-2">
          ¿Por qué son tan populares?
        </h3>
        <p class="text-surface-600">
          Estos productos destacan por su calidad, precio y satisfacción del cliente
        </p>
      </div>

      <div class="grid sm:grid-cols-3 gap-6 text-center">
        <div>
          <div class="w-12 h-12 bg-success-100 rounded-lg flex items-center justify-center mx-auto mb-3">
            <svg class="w-6 h-6 text-success-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h4 class="font-semibold text-surface-900 mb-1">Calidad garantizada</h4>
          <p class="text-sm text-surface-600">Productos verificados y con garantía incluida</p>
        </div>

        <div>
          <div class="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center mx-auto mb-3">
            <svg class="w-6 h-6 text-primary-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1" />
            </svg>
          </div>
          <h4 class="font-semibold text-surface-900 mb-1">Mejor precio</h4>
          <p class="text-sm text-surface-600">Precios competitivos y ofertas exclusivas</p>
        </div>

        <div>
          <div class="w-12 h-12 bg-accent-100 rounded-lg flex items-center justify-center mx-auto mb-3">
            <svg class="w-6 h-6 text-accent-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z" />
            </svg>
          </div>
          <h4 class="font-semibold text-surface-900 mb-1">Clientes satisfechos</h4>
          <p class="text-sm text-surface-600">Miles de reseñas positivas y compras repetidas</p>
        </div>
      </div>
    </div>
  </div>
</section>