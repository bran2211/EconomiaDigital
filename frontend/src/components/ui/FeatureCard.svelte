<script lang="ts">
  import Card from './Card.svelte';

  export let icon: string = '';
  export let title: string;
  export let description: string;
  export let href: string = '';
  export let variant: 'default' | 'primary' | 'accent' = 'default';
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let iconType: 'emoji' | 'svg' | 'image' = 'emoji';

  const variants = {
    default: {
      iconBg: 'bg-surface-100',
      iconColor: 'text-surface-600',
      titleColor: 'text-surface-900'
    },
    primary: {
      iconBg: 'bg-primary-100',
      iconColor: 'text-primary-600',
      titleColor: 'text-surface-900'
    },
    accent: {
      iconBg: 'bg-accent-100',
      iconColor: 'text-accent-600',
      titleColor: 'text-surface-900'
    }
  };

  const sizes = {
    sm: {
      cardPadding: 'sm',
      iconSize: 'w-8 h-8',
      iconText: 'text-lg',
      titleSize: 'text-sm',
      descSize: 'text-xs'
    },
    md: {
      cardPadding: 'md',
      iconSize: 'w-12 h-12',
      iconText: 'text-2xl',
      titleSize: 'text-base',
      descSize: 'text-sm'
    },
    lg: {
      cardPadding: 'lg',
      iconSize: 'w-16 h-16',
      iconText: 'text-3xl',
      titleSize: 'text-lg',
      descSize: 'text-base'
    }
  };

  $: currentVariant = variants[variant];
  $: currentSize = sizes[size];
</script>

<Card
  {href}
  hover={!!href}
  clickable={!!href}
  padding={currentSize.cardPadding}
  class="text-center group"
>
  <!-- Icon -->
  <div class="flex justify-center mb-4">
    <div class="flex items-center justify-center {currentSize.iconSize} {currentVariant.iconBg} rounded-full {currentVariant.iconColor} group-hover:scale-110 transition-transform duration-200">
      {#if iconType === 'emoji'}
        <span class="{currentSize.iconText}">{icon}</span>
      {:else if iconType === 'svg'}
        {@html icon}
      {:else if iconType === 'image'}
        <img src={icon} alt={title} class="w-full h-full object-cover rounded-full" />
      {/if}
    </div>
  </div>

  <!-- Content -->
  <div class="space-y-2">
    <h3 class="font-semibold {currentVariant.titleColor} {currentSize.titleSize}">
      {title}
    </h3>

    <p class="text-surface-600 {currentSize.descSize}">
      {description}
    </p>

    {#if href}
      <div class="pt-2 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
        <span class="text-primary-600 text-xs font-medium inline-flex items-center">
          Saber más
          <svg class="w-3 h-3 ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
          </svg>
        </span>
      </div>
    {/if}
  </div>
</Card>

<!-- Usage Examples:
Basic feature:
<FeatureCard
  icon="📦"
  title="Envío gratis"
  description="Desde Q150 en compras"
/>

With link:
<FeatureCard
  icon="💳"
  title="Pago contraentrega"
  description="Paga cuando recibas tu pedido"
  href="/info/pagos"
  variant="primary"
/>

Large with SVG icon:
<FeatureCard
  icon="<svg>...</svg>"
  iconType="svg"
  title="Soporte 24/7"
  description="Atención por WhatsApp las 24 horas"
  size="lg"
  variant="accent"
/>
-->