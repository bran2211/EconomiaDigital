<script lang="ts">
  export let width: string = '100%';
  export let height: string = '1rem';
  export let rounded: 'none' | 'sm' | 'md' | 'lg' | 'full' = 'md';
  export let animated: boolean = true;
  export let variant: 'default' | 'darker' = 'default';

  const roundedClasses = {
    none: 'rounded-none',
    sm: 'rounded-sm',
    md: 'rounded',
    lg: 'rounded-lg',
    full: 'rounded-full'
  };

  const variantClasses = {
    default: 'bg-surface-200',
    darker: 'bg-surface-300'
  };

  $: classes = `${variantClasses[variant]} ${roundedClasses[rounded]} ${animated ? 'animate-pulse' : ''}`;
</script>

<div
  class={classes}
  style="width: {width}; height: {height};"
  aria-hidden="true"
  role="presentation"
></div>

<!-- Usage Examples:
Basic skeleton:
<Skeleton />

Custom dimensions:
<Skeleton width="200px" height="24px" />

Circle avatar:
<Skeleton width="40px" height="40px" rounded="full" />

No animation:
<Skeleton animated={false} variant="darker" />
-->