<script lang="ts">
  import ProductCard from './ProductCard.svelte';
  import Button from '../ui/Button.svelte';

  export let title = 'Ofertas del día';
  export let subtitle = 'Aprovecha estos descuentos por tiempo limitado';
  export let products = [];
  export let showTimer = true;
  export let maxProducts = 6;

  // Timer para ofertas (termina en 24 horas)
  let timeLeft = {
    hours: 23,
    minutes: 59,
    seconds: 45
  };

  // Actualizar timer cada segundo
  let timerInterval;

  function startTimer() {
    timerInterval = setInterval(() => {
      if (timeLeft.seconds > 0) {
        timeLeft.seconds--;
      } else if (timeLeft.minutes > 0) {
        timeLeft.seconds = 59;
        timeLeft.minutes--;
      } else if (timeLeft.hours > 0) {
        timeLeft.seconds = 59;
        timeLeft.minutes = 59;
        timeLeft.hours--;
      }

      // Forzar actualización reactiva
      timeLeft = { ...timeLeft };
    }, 1000);
  }

  function stopTimer() {
    if (timerInterval) {
      clearInterval(timerInterval);
    }
  }

  // Formatear números con ceros
  function padNumber(num) {
    return num.toString().padStart(2, '0');
  }

  function goToOffers() {
    window.location.href = '/ofertas';
  }

  // Lifecycle
  import { onMount, onDestroy } from 'svelte';

  onMount(() => {
    if (showTimer) {
      startTimer();
    }
  });

  onDestroy(() => {
    stopTimer();
  });

  // Filtrar productos para mostrar solo los que tienen oferta
  $: displayProducts = products
    .filter(product => product.originalPrice && product.originalPrice > product.price)
    .slice(0, maxProducts);
</script>

<section class="py-12 lg:py-16 bg-gradient-to-br from-accent-50 to-warning-50">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

    <!-- Header -->
    <div class="text-center mb-8 lg:mb-12">
      <div class="flex items-center justify-center mb-4">
        <span class="text-4xl mr-3">🔥</span>
        <h2 class="text-3xl lg:text-4xl font-bold text-surface-900">
          {title}
        </h2>
      </div>

      <p class="text-lg text-surface-600 mb-6 max-w-2xl mx-auto">
        {subtitle}
      </p>

      <!-- Timer countdown -->
      {#if showTimer}
        <div class="inline-flex items-center bg-white rounded-lg shadow-sm p-4 mb-6">
          <span class="text-sm font-medium text-surface-600 mr-4">Ofertas terminan en:</span>

          <div class="flex items-center space-x-2">
            <!-- Horas -->
            <div class="bg-error-500 text-white px-3 py-2 rounded-lg text-center min-w-[3rem]">
              <div class="text-lg font-bold">{padNumber(timeLeft.hours)}</div>
              <div class="text-xs">hrs</div>
            </div>

            <span class="text-surface-400 font-bold">:</span>

            <!-- Minutos -->
            <div class="bg-error-500 text-white px-3 py-2 rounded-lg text-center min-w-[3rem]">
              <div class="text-lg font-bold">{padNumber(timeLeft.minutes)}</div>
              <div class="text-xs">min</div>
            </div>

            <span class="text-surface-400 font-bold">:</span>

            <!-- Segundos -->
            <div class="bg-error-500 text-white px-3 py-2 rounded-lg text-center min-w-[3rem]">
              <div class="text-lg font-bold">{padNumber(timeLeft.seconds)}</div>
              <div class="text-xs">seg</div>
            </div>
          </div>
        </div>
      {/if}
    </div>

    <!-- Products Grid -->
    {#if displayProducts.length > 0}
      <div class="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 lg:gap-6 mb-8">
        {#each displayProducts as product}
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
        {/each}
      </div>

      <!-- Ver más ofertas -->
      <div class="text-center">
        <Button
          variant="primary"
          size="lg"
          on:click={goToOffers}
        >
          Ver todas las ofertas
          <svg class="w-5 h-5 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 8l4 4m0 0l-4 4m4-4H3" />
          </svg>
        </Button>
      </div>
    {:else}
      <!-- Estado vacío -->
      <div class="text-center py-12">
        <div class="text-6xl mb-4">🎁</div>
        <h3 class="text-xl font-semibold text-surface-900 mb-2">
          ¡Pronto tendremos ofertas increíbles!
        </h3>
        <p class="text-surface-600 mb-6">
          Mantente atento a nuestras promociones especiales.
        </p>
        <Button
          variant="outline"
          size="md"
          on:click={goToOffers}
        >
          Explorar productos
        </Button>
      </div>
    {/if}

    <!-- Highlight box -->
    <div class="mt-12 bg-gradient-to-r from-primary-600 to-primary-700 rounded-xl text-white p-6 lg:p-8">
      <div class="grid lg:grid-cols-2 gap-6 items-center">
        <div>
          <h3 class="text-xl lg:text-2xl font-bold mb-2">
            ¿No quieres perderte ninguna oferta?
          </h3>
          <p class="text-primary-100 mb-4">
            Suscríbete a nuestras notificaciones y sé el primero en conocer descuentos exclusivos.
          </p>
        </div>
        <div class="lg:text-right">
          <Button
            variant="accent"
            size="lg"
          >
            📱 Notificarme
          </Button>
        </div>
      </div>
    </div>
  </div>
</section>

<style>
  /* Animación para el timer */
  .timer-pulse {
    animation: pulse 1s ease-in-out infinite;
  }

  @keyframes pulse {
    0%, 100% {
      opacity: 1;
    }
    50% {
      opacity: 0.8;
    }
  }
</style>