<script lang="ts">
  export let variant: 'primary' | 'success' | 'warning' | 'error' | 'accent' | 'neutral' = 'primary';
  export let size: 'sm' | 'md' = 'md';

  const baseClasses = 'inline-flex items-center font-medium rounded-full';

  const variants = {
    primary: 'bg-primary-100 text-primary-800',
    success: 'bg-success-100 text-success-800',
    warning: 'bg-warning-100 text-warning-800',
    error: 'bg-error-100 text-error-800',
    accent: 'bg-accent-100 text-accent-800',
    neutral: 'bg-surface-100 text-surface-800'
  };

  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm'
  };

  $: classes = `${baseClasses} ${variants[variant]} ${sizes[size]}`;
</script>

<span class={classes}>
  <slot />
</span>