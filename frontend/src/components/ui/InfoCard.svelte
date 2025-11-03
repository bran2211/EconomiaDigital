<script lang="ts">
  import Card from './Card.svelte';
  import Badge from './Badge.svelte';

  export let title: string;
  export let content: string = '';
  export let image: string = '';
  export let href: string = '';
  export let date: string = '';
  export let author: string = '';
  export let category: string = '';
  export let readTime: string = '';
  export let featured: boolean = false;
  export let layout: 'vertical' | 'horizontal' = 'vertical';
  export let size: 'sm' | 'md' | 'lg' = 'md';

  const sizes = {
    sm: {
      cardPadding: 'sm',
      imageHeight: 'h-32',
      titleSize: 'text-sm',
      contentSize: 'text-xs',
      metaSize: 'text-xs'
    },
    md: {
      cardPadding: 'md',
      imageHeight: 'h-40',
      titleSize: 'text-base',
      contentSize: 'text-sm',
      metaSize: 'text-xs'
    },
    lg: {
      cardPadding: 'lg',
      imageHeight: 'h-48',
      titleSize: 'text-lg',
      contentSize: 'text-base',
      metaSize: 'text-sm'
    }
  };

  $: currentSize = sizes[size];
</script>

<Card
  {href}
  hover={!!href}
  clickable={!!href}
  variant={featured ? 'elevated' : 'default'}
  shadow={featured ? 'lg' : 'sm'}
  padding="none"
  class="group overflow-hidden"
>
  {#if layout === 'vertical'}
    <!-- Vertical Layout -->
    {#if image}
      <div class="relative {currentSize.imageHeight} bg-surface-100 overflow-hidden">
        <img
          src={image}
          alt={title}
          class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
          loading="lazy"
        />
        {#if featured}
          <div class="absolute top-3 left-3">
            <Badge variant="accent" size="sm">Destacado</Badge>
          </div>
        {/if}
        {#if category}
          <div class="absolute bottom-3 left-3">
            <Badge variant="primary" size="sm">{category}</Badge>
          </div>
        {/if}
      </div>
    {/if}

    <div class="{currentSize.cardPadding} space-y-3">
      <!-- Meta info -->
      {#if date || author || readTime}
        <div class="flex items-center space-x-3 text-surface-500 {currentSize.metaSize}">
          {#if date}
            <span>{date}</span>
          {/if}
          {#if author}
            <span>• Por {author}</span>
          {/if}
          {#if readTime}
            <span>• {readTime} min lectura</span>
          {/if}
        </div>
      {/if}

      <!-- Title -->
      <h3 class="font-semibold text-surface-900 {currentSize.titleSize} group-hover:text-primary-600 transition-colors">
        {title}
      </h3>

      <!-- Content -->
      {#if content}
        <p class="text-surface-600 {currentSize.contentSize} line-clamp-3">
          {content}
        </p>
      {/if}

      <!-- Read more -->
      {#if href}
        <div class="pt-2">
          <span class="text-primary-600 {currentSize.metaSize} font-medium group-hover:text-primary-700 inline-flex items-center">
            Leer más
            <svg class="w-3 h-3 ml-1 group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
            </svg>
          </span>
        </div>
      {/if}
    </div>
  {:else}
    <!-- Horizontal Layout -->
    <div class="flex">
      {#if image}
        <div class="flex-shrink-0 w-24 sm:w-32 md:w-40 {currentSize.imageHeight} bg-surface-100 overflow-hidden">
          <img
            src={image}
            alt={title}
            class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
            loading="lazy"
          />
        </div>
      {/if}

      <div class="flex-1 {currentSize.cardPadding} space-y-2">
        <!-- Badges -->
        {#if featured || category}
          <div class="flex space-x-2">
            {#if featured}
              <Badge variant="accent" size="sm">Destacado</Badge>
            {/if}
            {#if category}
              <Badge variant="primary" size="sm">{category}</Badge>
            {/if}
          </div>
        {/if}

        <!-- Title -->
        <h3 class="font-semibold text-surface-900 {currentSize.titleSize} group-hover:text-primary-600 transition-colors line-clamp-2">
          {title}
        </h3>

        <!-- Content -->
        {#if content}
          <p class="text-surface-600 {currentSize.contentSize} line-clamp-2">
            {content}
          </p>
        {/if}

        <!-- Meta -->
        <div class="flex items-center justify-between text-surface-500 {currentSize.metaSize}">
          <div class="flex space-x-2">
            {#if date}
              <span>{date}</span>
            {/if}
            {#if author}
              <span>• {author}</span>
            {/if}
          </div>
          {#if readTime}
            <span>{readTime} min</span>
          {/if}
        </div>
      </div>
    </div>
  {/if}
</Card>

<!-- Usage Examples:
Blog post card:
<InfoCard
  title="Guía completa de electrodomésticos 2024"
  content="Descubre todo lo que necesitas saber antes de comprar electrodomésticos para tu hogar..."
  image="https://images.unsplash.com/photo-1556909114-f6e7ad7d3136?w=400"
  href="/blog/guia-electrodomesticos-2024"
  date="15 Mar 2024"
  author="Carlos López"
  category="Guías"
  readTime="5"
  featured={true}
/>

Horizontal news card:
<InfoCard
  title="Nuevas ofertas en smartphones"
  content="Aprovecha descuentos de hasta 30% en los mejores smartphones del mercado"
  image="https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=400"
  href="/noticias/ofertas-smartphones"
  date="10 Mar 2024"
  layout="horizontal"
  size="sm"
/>
-->