<script lang="ts">
  import Carousel from '../ui/Carousel.svelte';
  import Button from '../ui/Button.svelte';

  export let banners: Array<{
    id: string;
    title: string;
    subtitle: string;
    description?: string;
    image: string;
    ctaPrimary?: {
      text: string;
      href: string;
    };
    ctaSecondary?: {
      text: string;
      href: string;
    };
    textPosition?: 'left' | 'center' | 'right';
    overlay?: boolean;
    backgroundColor?: string;
  }> = [];

  export let height: string = '500px';
  export let autoplay: boolean = true;
  export let autoplayInterval: number = 6000;
</script>

{#if banners.length > 0}
  <div class="relative">
    <Carousel
      items={banners}
      {autoplay}
      {autoplayInterval}
      {height}
      slidesToShow={1}
      slidesToScroll={1}
      showDots={true}
      showArrows={true}
      infinite={true}
    >
      <div slot="default" let:item class="relative w-full h-full">
        <!-- Background -->
        <div
          class="absolute inset-0 bg-cover bg-center bg-no-repeat"
          style="background-image: url({item.image}); {item.backgroundColor ? `background-color: ${item.backgroundColor};` : ''}"
        >
          <!-- Overlay -->
          {#if item.overlay !== false}
            <div class="absolute inset-0 bg-black bg-opacity-40"></div>
          {/if}
        </div>

        <!-- Content -->
        <div class="relative z-10 h-full flex items-center">
          <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
            <div
              class="max-w-2xl"
              class:mx-auto={item.textPosition === 'center'}
              class:ml-auto={item.textPosition === 'right'}
              class:text-center={item.textPosition === 'center'}
              class:text-right={item.textPosition === 'right'}
            >
              <!-- Title -->
              <h1 class="text-4xl sm:text-5xl lg:text-6xl font-bold text-white mb-4 leading-tight">
                {item.title}
              </h1>

              <!-- Subtitle -->
              <p class="text-xl sm:text-2xl text-white/90 mb-6 leading-relaxed">
                {item.subtitle}
              </p>

              <!-- Description -->
              {#if item.description}
                <p class="text-lg text-white/80 mb-8 leading-relaxed">
                  {item.description}
                </p>
              {/if}

              <!-- CTAs -->
              {#if item.ctaPrimary || item.ctaSecondary}
                <div class="flex flex-col sm:flex-row gap-4">
                  {#if item.ctaPrimary}
                    <Button
                      variant="accent"
                      size="lg"
                      href={item.ctaPrimary.href}
                      class="shadow-lg hover:shadow-xl"
                    >
                      {item.ctaPrimary.text}
                    </Button>
                  {/if}

                  {#if item.ctaSecondary}
                    <Button
                      variant="outline"
                      size="lg"
                      href={item.ctaSecondary.href}
                      class="bg-white/10 border-white/30 text-white hover:bg-white/20 backdrop-blur-sm"
                    >
                      {item.ctaSecondary.text}
                    </Button>
                  {/if}
                </div>
              {/if}
            </div>
          </div>
        </div>

        <!-- Decorative elements -->
        <div class="absolute inset-0 pointer-events-none">
          <!-- Gradient overlay -->
          <div class="absolute inset-0 bg-gradient-to-r from-black/20 via-transparent to-transparent"></div>

          <!-- Floating shapes -->
          <div class="absolute top-10 right-10 w-32 h-32 bg-white/5 rounded-full animate-pulse"></div>
          <div class="absolute bottom-20 left-20 w-24 h-24 bg-accent-500/20 rounded-full animate-bounce" style="animation-delay: 1s;"></div>
        </div>
      </div>
    </Carousel>
  </div>
{/if}

<!-- Usage Examples:
Hero carousel with multiple banners:
<HeroCarousel
  banners={[
    {
      id: '1',
      title: 'Nuevos productos Apple',
      subtitle: 'iPhone 15 Pro Max disponible ahora',
      description: 'Descubre la nueva generación de smartphones con tecnología Pro',
      image: 'https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=1200',
      ctaPrimary: { text: 'Comprar ahora', href: '/productos/iphone-15-pro' },
      ctaSecondary: { text: 'Ver características', href: '/productos/iphone-15-pro#specs' },
      textPosition: 'left'
    },
    {
      id: '2',
      title: '🔥 Black Friday',
      subtitle: 'Hasta 50% de descuento',
      description: 'En electrodomésticos seleccionados por tiempo limitado',
      image: 'https://images.unsplash.com/photo-1607082348824-0a96f2a4b9da?w=1200',
      ctaPrimary: { text: 'Ver ofertas', href: '/ofertas' },
      textPosition: 'center'
    }
  ]}
  height="600px"
  autoplay={true}
  autoplayInterval={5000}
/>

Single banner:
<HeroCarousel
  banners={[singleBanner]}
  height="400px"
  autoplay={false}
/>
-->