<script lang="ts">
  import Skeleton from './Skeleton.svelte';
  import Card from './Card.svelte';

  export let variant: 'product' | 'category' | 'feature' | 'info' | 'custom' = 'product';
  export let showImage: boolean = true;
  export let showTitle: boolean = true;
  export let showDescription: boolean = true;
  export let showActions: boolean = true;
  export let size: 'sm' | 'md' | 'lg' = 'md';

  const sizes = {
    sm: {
      imageHeight: '96px',
      titleHeight: '16px',
      descHeight: '12px',
      buttonHeight: '28px',
      spacing: 'space-y-2'
    },
    md: {
      imageHeight: '128px',
      titleHeight: '20px',
      descHeight: '14px',
      buttonHeight: '36px',
      spacing: 'space-y-3'
    },
    lg: {
      imageHeight: '160px',
      titleHeight: '24px',
      descHeight: '16px',
      buttonHeight: '40px',
      spacing: 'space-y-4'
    }
  };

  $: currentSize = sizes[size];
</script>

<Card padding={size === 'sm' ? 'sm' : 'md'}>
  <div class={currentSize.spacing}>
    {#if showImage}
      <!-- Image skeleton -->
      <Skeleton
        height={currentSize.imageHeight}
        rounded="lg"
      />
    {/if}

    {#if variant === 'product'}
      <!-- Product card skeleton -->
      {#if showTitle}
        <Skeleton height={currentSize.titleHeight} width="85%" />
      {/if}

      {#if showDescription}
        <Skeleton height={currentSize.descHeight} width="100%" />
        <Skeleton height={currentSize.descHeight} width="60%" />
      {/if}

      <!-- Price skeleton -->
      <div class="flex items-center space-x-2">
        <Skeleton height={currentSize.titleHeight} width="80px" />
        <Skeleton height={currentSize.descHeight} width="60px" variant="darker" />
      </div>

      <!-- Rating skeleton -->
      <div class="flex items-center space-x-2">
        <Skeleton height="16px" width="80px" />
        <Skeleton height="12px" width="40px" />
      </div>

      {#if showActions}
        <div class="flex space-x-2">
          <Skeleton height={currentSize.buttonHeight} width="100%" />
          <Skeleton height={currentSize.buttonHeight} width="40px" />
        </div>
      {/if}

    {:else if variant === 'category'}
      <!-- Category card skeleton -->
      {#if showTitle}
        <div class="flex items-center justify-between">
          <Skeleton height={currentSize.titleHeight} width="70%" />
          <Skeleton height="16px" width="30px" rounded="full" />
        </div>
      {/if}

      {#if showDescription}
        <Skeleton height={currentSize.descHeight} width="100%" />
        <Skeleton height={currentSize.descHeight} width="40%" />
      {/if}

      {#if showActions}
        <Skeleton height={currentSize.descHeight} width="90px" />
      {/if}

    {:else if variant === 'feature'}
      <!-- Feature card skeleton -->
      <div class="text-center space-y-3">
        <div class="flex justify-center">
          <Skeleton width="48px" height="48px" rounded="full" />
        </div>

        {#if showTitle}
          <Skeleton height={currentSize.titleHeight} width="60%" />
        {/if}

        {#if showDescription}
          <Skeleton height={currentSize.descHeight} width="100%" />
          <Skeleton height={currentSize.descHeight} width="80%" />
        {/if}
      </div>

    {:else if variant === 'info'}
      <!-- Info/Blog card skeleton -->
      {#if showTitle}
        <Skeleton height={currentSize.titleHeight} width="90%" />
      {/if}

      {#if showDescription}
        <Skeleton height={currentSize.descHeight} width="100%" />
        <Skeleton height={currentSize.descHeight} width="100%" />
        <Skeleton height={currentSize.descHeight} width="70%" />
      {/if}

      <!-- Meta info skeleton -->
      <div class="flex items-center space-x-4">
        <Skeleton height="12px" width="60px" />
        <Skeleton height="12px" width="80px" />
        <Skeleton height="12px" width="40px" />
      </div>

    {:else}
      <!-- Custom skeleton -->
      {#if showTitle}
        <Skeleton height={currentSize.titleHeight} width="75%" />
      {/if}

      {#if showDescription}
        <Skeleton height={currentSize.descHeight} width="100%" />
        <Skeleton height={currentSize.descHeight} width="85%" />
      {/if}

      {#if showActions}
        <Skeleton height={currentSize.buttonHeight} width="100px" />
      {/if}
    {/if}
  </div>
</Card>

<!-- Usage Examples:
Product skeleton:
<SkeletonCard variant="product" />

Category skeleton without image:
<SkeletonCard
  variant="category"
  showImage={false}
  size="sm"
/>

Feature skeleton:
<SkeletonCard variant="feature" size="lg" />

Blog post skeleton:
<SkeletonCard variant="info" />

Custom skeleton:
<SkeletonCard
  variant="custom"
  showImage={false}
  showActions={false}
/>
-->