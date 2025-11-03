<script lang="ts">
  export let items: Array<{
    label: string;
    href?: string;
    current?: boolean;
  }> = [];
  export let separator: string = '›';
  export let size: 'sm' | 'md' | 'lg' = 'md';
  export let showHome: boolean = true;

  const sizeClasses = {
    sm: 'text-xs',
    md: 'text-sm',
    lg: 'text-base'
  };

  // Asegurar que el último item esté marcado como current
  $: processedItems = items.map((item, index) => ({
    ...item,
    current: index === items.length - 1
  }));

  // Agregar home si se especifica
  $: finalItems = showHome && items.length > 0 && items[0]?.href !== '/'
    ? [{ label: 'Inicio', href: '/' }, ...processedItems]
    : processedItems;
</script>

{#if finalItems.length > 0}
  <nav aria-label="Breadcrumb" class="flex {sizeClasses[size]}">
    <ol class="inline-flex items-center space-x-1 md:space-x-3">
      {#each finalItems as item, index}
        <li class="inline-flex items-center">
          {#if index > 0}
            <span class="mx-2 text-surface-400" aria-hidden="true">
              {separator}
            </span>
          {/if}

          {#if item.current}
            <span class="text-surface-700 font-medium" aria-current="page">
              {item.label}
            </span>
          {:else if item.href}
            <a
              href={item.href}
              class="text-surface-500 hover:text-primary-600 transition-colors font-medium"
            >
              {item.label}
            </a>
          {:else}
            <span class="text-surface-500">
              {item.label}
            </span>
          {/if}
        </li>
      {/each}
    </ol>
  </nav>
{/if}

<!-- Usage Examples:
Basic breadcrumbs:
<Breadcrumbs
  items={[
    { label: 'Productos', href: '/productos' },
    { label: 'Electrónicos', href: '/productos/electronicos' },
    { label: 'Smartphones', href: '/productos/electronicos/smartphones' },
    { label: 'iPhone 15 Pro Max' }
  ]}
/>

Without home:
<Breadcrumbs
  showHome={false}
  items={[
    { label: 'Cuenta', href: '/cuenta' },
    { label: 'Pedidos', href: '/cuenta/pedidos' },
    { label: 'Pedido #12345' }
  ]}
/>

Custom separator and size:
<Breadcrumbs
  separator="/"
  size="lg"
  items={[
    { label: 'Blog', href: '/blog' },
    { label: 'Guías', href: '/blog/guias' },
    { label: 'Cómo elegir electrodomésticos' }
  ]}
/>
-->