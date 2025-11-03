<script lang="ts">
  import Card from './Card.svelte';
  import Badge from './Badge.svelte';

  export let title: string;
  export let description: string = '';
  export let image: string = '';
  export let icon: string = '';
  export let productCount: number = 0;
  export let href: string = '';
  export let isNew: boolean = false;
  export let featured: boolean = false;
  export let size: 'sm' | 'md' | 'lg' = 'md';

  const sizes = {
    sm: { cardPadding: 'sm', imageSize: 'h-24', titleSize: 'text-sm', descSize: 'text-xs' },
    md: { cardPadding: 'md', imageSize: 'h-32', titleSize: 'text-base', descSize: 'text-sm' },
    lg: { cardPadding: 'lg', imageSize: 'h-40', titleSize: 'text-lg', descSize: 'text-base' }
  };

  $: currentSize = sizes[size];
</script>

<Card
  {href}
  hover
  clickable
  variant={featured ? 'elevated' : 'default'}
  shadow={featured ? 'lg' : 'sm'}
  padding={currentSize.cardPadding}
  class="group relative overflow-hidden"
>
  <!-- Badge -->
  {#if isNew || featured}
    <div class="absolute top-3 right-3 z-10">
      {#if isNew}
        <Badge variant="accent" size="sm">Nuevo</Badge>
      {/if}
      {#if featured}
        <Badge variant="primary" size="sm">Destacado</Badge>
      {/if}
    </div>
  {/if}

  <!-- Image or Icon -->
  {#if image}
    <div class="relative {currentSize.imageSize} bg-surface-100 rounded-lg mb-4 overflow-hidden">
      <img
        src={image}
        alt={title}
        class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
        loading="lazy"
      />
      <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-10 transition-opacity duration-300"></div>
    </div>
  {:else if icon}
    <div class="flex items-center justify-center {currentSize.imageSize} bg-primary-50 rounded-lg mb-4 text-primary-600">
      <span class="text-3xl">{icon}</span>
    </div>
  {/if}

  <!-- Content -->
  <div class="space-y-2">
    <div class="flex items-start justify-between">
      <h3 class="font-semibold text-surface-900 {currentSize.titleSize} group-hover:text-primary-600 transition-colors">
        {title}
      </h3>

      {#if productCount > 0}
        <span class="text-xs text-surface-500 bg-surface-100 px-2 py-1 rounded-full ml-2 whitespace-nowrap">
          {productCount} producto{productCount !== 1 ? 's' : ''}
        </span>
      {/if}
    </div>

    {#if description}
      <p class="text-surface-600 {currentSize.descSize} line-clamp-2">
        {description}
      </p>
    {/if}

    <!-- Action -->
    <div class="pt-2">
      <span class="text-primary-600 {currentSize.descSize} font-medium group-hover:text-primary-700 inline-flex items-center">
        Ver productos
        <svg class="w-4 h-4 ml-1 group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>
      </span>
    </div>
  </div>
</Card>

<!-- Usage Examples:
<CategoryCard
  title="Electrónicos"
  description="Smartphones, laptops, tablets y más"
  icon="📱"
  productCount={245}
  href="/categorias/electronicos"
  isNew={true}
/>

<CategoryCard
  title="Electrodomésticos"
  description="Refrigeradoras, lavadoras, estufas para tu hogar"
  image="https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=400"
  productCount={89}
  href="/categorias/electrodomesticos"
  featured={true}
  size="lg"
/>
-->