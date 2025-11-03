<script lang="ts">
  export let variant: 'default' | 'outlined' | 'elevated' | 'flat' = 'default';
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let padding: 'none' | 'sm' | 'md' | 'lg' = 'md';
  export let rounded: 'none' | 'sm' | 'md' | 'lg' | 'xl' = 'md';
  export let shadow: 'none' | 'sm' | 'md' | 'lg' = 'sm';
  export let hover: boolean = false;
  export let clickable: boolean = false;
  export let href: string | undefined = undefined;
  export let target: string = '_self';

  const baseClasses = 'block transition-all duration-200';

  const variants = {
    default: 'bg-white border border-surface-200',
    outlined: 'bg-white border-2 border-surface-300',
    elevated: 'bg-white border-0',
    flat: 'bg-surface-50 border-0'
  };

  const paddings = {
    none: 'p-0',
    sm: 'p-3',
    md: 'p-4',
    lg: 'p-6'
  };

  const roundeds = {
    none: 'rounded-none',
    sm: 'rounded-sm',
    md: 'rounded-lg',
    lg: 'rounded-xl',
    xl: 'rounded-2xl'
  };

  const shadows = {
    none: 'shadow-none',
    sm: 'shadow-sm',
    md: 'shadow-md',
    lg: 'shadow-lg'
  };

  const hoverEffects = hover ? 'hover:shadow-md hover:-translate-y-0.5 hover:border-primary-200' : '';
  const clickableStyles = clickable ? 'cursor-pointer active:scale-95' : '';

  $: classes = `${baseClasses} ${variants[variant]} ${paddings[padding]} ${roundeds[rounded]} ${shadows[shadow]} ${hoverEffects} ${clickableStyles}`;
</script>

{#if href}
  <a
    {href}
    {target}
    class={classes}
    on:click
  >
    <slot />
  </a>
{:else}
  <div
    class={classes}
    class:cursor-pointer={clickable}
    on:click
    on:keydown
    role={clickable ? 'button' : undefined}
    tabindex={clickable ? 0 : undefined}
  >
    <slot />
  </div>
{/if}

<!-- Usage Examples:
Basic card:
<Card>
  <h3>Card Title</h3>
  <p>Card content...</p>
</Card>

Clickable card with hover:
<Card clickable hover on:click={handleClick}>
  <h3>Interactive Card</h3>
</Card>

Link card:
<Card href="/product/123" hover>
  <h3>Product Card</h3>
</Card>

Elevated card with custom styling:
<Card variant="elevated" shadow="lg" padding="lg" rounded="xl">
  <h3>Premium Card</h3>
</Card>

Flat card for lists:
<Card variant="flat" padding="sm" rounded="sm">
  <div class="flex items-center space-x-3">
    <img src="..." class="w-10 h-10 rounded-full" alt="Avatar" />
    <div>
      <h4>User Name</h4>
      <p class="text-sm text-surface-600">user@email.com</p>
    </div>
  </div>
</Card>
-->