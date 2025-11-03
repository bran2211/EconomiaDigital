<script lang="ts">
  import Button from '../ui/Button.svelte';

  // Props configurables
  export let title = 'Compra fácil, vive mejor';
  export let subtitle = 'Encuentra los mejores productos al mejor precio en Guatemala';
  export let ctaPrimary = 'Ver productos';
  export let ctaSecondary = '🔥 Ofertas del día';
  export let backgroundImage = '';
  export let showBenefits = true;

  // Beneficios destacados
  const benefits = [
    {
      icon: '📦',
      title: 'Envío gratis',
      description: 'Desde Q150'
    },
    {
      icon: '💳',
      title: 'Pago contraentrega',
      description: 'Paga al recibir'
    },
    {
      icon: '💬',
      title: 'Soporte WhatsApp',
      description: 'Ayuda inmediata'
    }
  ];

  function handlePrimaryAction() {
    window.location.href = '/productos';
  }

  function handleSecondaryAction() {
    window.location.href = '/ofertas';
  }
</script>

<section class="relative overflow-hidden">
  <!-- Background -->
  <div class="absolute inset-0 bg-gradient-to-br from-primary-600 via-primary-700 to-primary-800">
    {#if backgroundImage}
      <img
        src={backgroundImage}
        alt="Hero background"
        class="w-full h-full object-cover opacity-20"
        loading="lazy"
      />
    {/if}
    <!-- Overlay pattern -->
    <div class="absolute inset-0 bg-black/10"></div>
  </div>

  <!-- Content -->
  <div class="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-20">
    <div class="grid lg:grid-cols-2 gap-8 lg:gap-12 items-center">

      <!-- Text Content -->
      <div class="text-white">
        <!-- Badge/Announcement -->
        <div class="inline-flex items-center bg-accent-500 text-white px-3 py-1 rounded-full text-sm font-medium mb-6">
          <span class="animate-pulse mr-2">🎉</span>
          Nuevos productos cada semana
        </div>

        <!-- Main Heading -->
        <h1 class="text-4xl sm:text-5xl lg:text-6xl font-bold mb-6 leading-tight">
          {title}
        </h1>

        <!-- Subtitle -->
        <p class="text-lg sm:text-xl text-primary-100 mb-8 max-w-lg">
          {subtitle}
        </p>

        <!-- Call to Action Buttons -->
        <div class="flex flex-col sm:flex-row gap-4 mb-8">
          <Button
            variant="accent"
            size="lg"
            on:click={handlePrimaryAction}
          >
            {ctaPrimary}
          </Button>

          <Button
            variant="ghost"
            size="lg"
            on:click={handleSecondaryAction}
            class="!text-white !border-white/30 hover:!bg-white/10"
          >
            {ctaSecondary}
          </Button>
        </div>

        <!-- Trust indicators -->
        <div class="flex flex-wrap items-center gap-6 text-sm text-primary-200">
          <div class="flex items-center">
            <svg class="w-5 h-5 text-accent-400 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
            </svg>
            Más de 1,000 productos INSSA
          </div>
          <div class="flex items-center">
            <svg class="w-5 h-5 text-accent-400 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
            </svg>
            Entrega en toda Guatemala
          </div>
          <div class="flex items-center">
            <svg class="w-5 h-5 text-accent-400 mr-2" fill="currentColor" viewBox="0 0 20 20">
              <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd" />
            </svg>
            Garantía INSSA incluida
          </div>
        </div>
      </div>

      <!-- Visual Content -->
      <div class="relative">
        <!-- Product showcase or illustration -->
        <div class="relative bg-white/10 backdrop-blur-sm rounded-2xl p-6 lg:p-8">
          <!-- Featured products preview -->
          <div class="grid grid-cols-2 gap-4 mb-6">
            <div class="bg-white rounded-lg p-4 shadow-sm">
              <div class="bg-surface-100 h-16 rounded-lg mb-2"></div>
              <div class="text-xs text-surface-600 font-medium">iPhone 15 Pro</div>
              <div class="text-sm font-bold text-primary-600">Q8,750</div>
            </div>
            <div class="bg-white rounded-lg p-4 shadow-sm">
              <div class="bg-surface-100 h-16 rounded-lg mb-2"></div>
              <div class="text-xs text-surface-600 font-medium">Samsung TV</div>
              <div class="text-sm font-bold text-primary-600">Q4,500</div>
            </div>
          </div>

          <!-- Stats -->
          <div class="grid grid-cols-3 gap-4 text-center text-white">
            <div>
              <div class="text-2xl font-bold text-accent-400">2k+</div>
              <div class="text-xs opacity-80">Productos</div>
            </div>
            <div>
              <div class="text-2xl font-bold text-accent-400">5k+</div>
              <div class="text-xs opacity-80">Clientes</div>
            </div>
            <div>
              <div class="text-2xl font-bold text-accent-400">4.8</div>
              <div class="text-xs opacity-80">Rating</div>
            </div>
          </div>
        </div>

        <!-- Floating elements -->
        <div class="absolute -top-2 -right-2 bg-accent-500 text-white px-3 py-2 rounded-lg text-sm font-bold shadow-lg animate-bounce z-10">
          ¡Nuevo!
        </div>
        <div class="absolute -bottom-2 -left-2 bg-error-500 text-white px-3 py-2 rounded-lg text-sm font-bold shadow-lg z-10 whitespace-nowrap">
          -30% OFF
        </div>
      </div>
    </div>
  </div>

  <!-- Benefits Section -->
  {#if showBenefits}
    <div class="relative bg-white/5 backdrop-blur-sm border-t border-white/10">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div class="grid sm:grid-cols-3 gap-6 text-center">
          {#each benefits as benefit}
            <div class="text-white">
              <div class="text-3xl mb-2">{benefit.icon}</div>
              <div class="font-semibold mb-1">{benefit.title}</div>
              <div class="text-sm text-primary-200">{benefit.description}</div>
            </div>
          {/each}
        </div>
      </div>
    </div>
  {/if}
</section>

<style>
  @keyframes float {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-10px); }
  }

  .animate-float {
    animation: float 3s ease-in-out infinite;
  }
</style>